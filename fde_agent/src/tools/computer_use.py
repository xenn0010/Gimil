"""
Computer Use Tools for FDE Agent
Enables the agent to control mouse, keyboard, and take screenshots

NOTE: Screenshots return UI element descriptions instead of raw base64 to avoid
      overwhelming the LLM context window.
"""

from langchain_core.tools import tool
import subprocess
import base64
import os
import tempfile
import platform
import httpx

# Detect OS for correct automation commands
IS_MAC = platform.system() == "Darwin"

# Vision API for parsing screenshots (if available)
VISION_API_URL = "http://165.245.133.196:8081"

# Global storage for last screenshot (in case vision tools need it)
_last_screenshot_base64 = None


def _check_vision_api() -> bool:
    """Check if vision API is available."""
    try:
        with httpx.Client(timeout=5) as client:
            resp = client.get(f"{VISION_API_URL}/health")
            return resp.status_code == 200
    except:
        return False


def _get_macos_ui_elements() -> str:
    """Use macOS accessibility APIs to get UI elements from the frontmost app."""
    if not IS_MAC:
        return "macOS accessibility not available on this platform"

    script = '''
    tell application "System Events"
        set frontApp to first application process whose frontmost is true
        set appName to name of frontApp
        set windowInfo to ""

        try
            set frontWindow to front window of frontApp
            set windowTitle to name of frontWindow
            set windowInfo to "Window: " & windowTitle & linefeed

            -- Get all UI elements (buttons, text fields, etc.)
            set allElements to ""

            -- Get buttons
            try
                set btns to buttons of frontWindow
                repeat with btn in btns
                    try
                        set btnName to name of btn
                        set btnPos to position of btn
                        set allElements to allElements & "[Button] " & btnName & " at (" & (item 1 of btnPos) & ", " & (item 2 of btnPos) & ")" & linefeed
                    end try
                end repeat
            end try

            -- Get text fields
            try
                set fields to text fields of frontWindow
                set fieldNum to 1
                repeat with fld in fields
                    try
                        set fldValue to value of fld
                        set fldPos to position of fld
                        set fldSize to size of fld
                        set allElements to allElements & "[TextField #" & fieldNum & "] value='" & fldValue & "' at (" & (item 1 of fldPos) & ", " & (item 2 of fldPos) & ") size=" & (item 1 of fldSize) & "x" & (item 2 of fldSize) & linefeed
                        set fieldNum to fieldNum + 1
                    end try
                end repeat
            end try

            -- Get static text (limited to first 20 to avoid context overflow)
            try
                set texts to static texts of frontWindow
                set textNum to 0
                repeat with txt in texts
                    if textNum < 20 then
                        try
                            set txtValue to value of txt
                            set txtPos to position of txt
                            if txtValue is not "" and length of txtValue < 100 then
                                set allElements to allElements & "[Text] '" & txtValue & "' at (" & (item 1 of txtPos) & ", " & (item 2 of txtPos) & ")" & linefeed
                                set textNum to textNum + 1
                            end if
                        end try
                    end if
                end repeat
            end try

            -- Get links
            try
                set links to links of frontWindow
                repeat with lnk in links
                    try
                        set lnkName to name of lnk
                        set lnkPos to position of lnk
                        set allElements to allElements & "[Link] " & lnkName & " at (" & (item 1 of lnkPos) & ", " & (item 2 of lnkPos) & ")" & linefeed
                    end try
                end repeat
            end try

            -- Get checkboxes
            try
                set checks to checkboxes of frontWindow
                repeat with chk in checks
                    try
                        set chkName to name of chk
                        set chkPos to position of chk
                        set chkValue to value of chk
                        set allElements to allElements & "[Checkbox] " & chkName & " (checked=" & chkValue & ") at (" & (item 1 of chkPos) & ", " & (item 2 of chkPos) & ")" & linefeed
                    end try
                end repeat
            end try

            -- Get pop up buttons (dropdowns)
            try
                set popups to pop up buttons of frontWindow
                repeat with pop in popups
                    try
                        set popName to name of pop
                        set popPos to position of pop
                        set popValue to value of pop
                        set allElements to allElements & "[Dropdown] " & popName & " value='" & popValue & "' at (" & (item 1 of popPos) & ", " & (item 2 of popPos) & ")" & linefeed
                    end try
                end repeat
            end try

        end try

        return "Application: " & appName & linefeed & windowInfo & linefeed & "UI Elements:" & linefeed & allElements
    end tell
    '''

    try:
        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return result.stdout.strip() or "No UI elements found"
        else:
            return f"Error getting UI elements: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Timeout getting UI elements"
    except Exception as e:
        return f"Error: {e}"


@tool
def take_screenshot() -> str:
    """
    Takes a screenshot and returns a DESCRIPTION of the screen UI elements.
    Returns text describing buttons, text fields, links, and their positions.
    Use this to understand what's on screen before clicking or typing.

    NOTE: Returns UI description, NOT raw image data (to fit in context).
    """
    global _last_screenshot_base64

    try:
        # Take screenshot (store for potential vision API use)
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            screenshot_path = f.name

        if IS_MAC:
            subprocess.run(['screencapture', '-x', screenshot_path], check=True)
        else:
            try:
                subprocess.run(['scrot', screenshot_path], check=True)
            except FileNotFoundError:
                subprocess.run(['import', '-window', 'root', screenshot_path], check=True)

        # Read and encode (store for later)
        with open(screenshot_path, 'rb') as f:
            _last_screenshot_base64 = base64.b64encode(f.read()).decode()

        # Cleanup
        os.unlink(screenshot_path)

        # Try vision API first
        if _check_vision_api():
            try:
                with httpx.Client(timeout=120) as client:
                    resp = client.post(
                        f"{VISION_API_URL}/v1/vision/parse",
                        json={"image_base64": _last_screenshot_base64}
                    )
                    resp.raise_for_status()
                    data = resp.json()
                return data.get("elements_text", f"Found {len(data.get('elements', []))} elements")
            except Exception as e:
                pass  # Fall through to macOS fallback

        # Fallback to macOS accessibility
        if IS_MAC:
            return _get_macos_ui_elements()

        return "Screenshot taken but no vision API available to parse it"

    except Exception as e:
        return f"Error taking screenshot: {e}"


@tool
def get_raw_screenshot() -> str:
    """
    Returns the raw base64 screenshot data from the last take_screenshot call.
    WARNING: This returns a VERY large string (megabytes) - only use if you
    need to send the image to an external vision service.
    """
    global _last_screenshot_base64
    if _last_screenshot_base64:
        return f"Screenshot data available ({len(_last_screenshot_base64)} chars). Use vision tools to analyze."
    return "No screenshot available. Call take_screenshot first."


@tool
def click_at(x: int, y: int) -> str:
    """
    Clicks at the specified screen coordinates (x, y).
    Use find_element_to_click first to get coordinates.

    Args:
        x: X coordinate on screen
        y: Y coordinate on screen
    """
    try:
        if IS_MAC:
            # macOS: use cliclick (brew install cliclick) or AppleScript
            try:
                subprocess.run(['cliclick', f'c:{x},{y}'], check=True)
            except FileNotFoundError:
                # Fallback to AppleScript
                script = f'''
                tell application "System Events"
                    click at {{{x}, {y}}}
                end tell
                '''
                subprocess.run(['osascript', '-e', script], check=True)
        else:
            # Linux: use xdotool
            subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '1'], check=True)

        return f"Clicked at ({x}, {y})"
    except Exception as e:
        return f"Error clicking: {e}"


@tool
def double_click_at(x: int, y: int) -> str:
    """
    Double-clicks at the specified screen coordinates (x, y).
    Use for opening files or applications.

    Args:
        x: X coordinate on screen
        y: Y coordinate on screen
    """
    try:
        if IS_MAC:
            try:
                subprocess.run(['cliclick', f'dc:{x},{y}'], check=True)
            except FileNotFoundError:
                script = f'''
                tell application "System Events"
                    click at {{{x}, {y}}}
                    delay 0.1
                    click at {{{x}, {y}}}
                end tell
                '''
                subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '--repeat', '2', '1'], check=True)

        return f"Double-clicked at ({x}, {y})"
    except Exception as e:
        return f"Error double-clicking: {e}"


@tool
def type_text(text: str) -> str:
    """
    Types the specified text using the keyboard.
    Click on a text field first before typing.

    Args:
        text: The text to type
    """
    try:
        if IS_MAC:
            try:
                # cliclick for typing
                subprocess.run(['cliclick', f't:{text}'], check=True)
            except FileNotFoundError:
                # AppleScript fallback
                escaped = text.replace('"', '\\"')
                script = f'''
                tell application "System Events"
                    keystroke "{escaped}"
                end tell
                '''
                subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['xdotool', 'type', '--', text], check=True)

        return f"Typed: {text}"
    except Exception as e:
        return f"Error typing: {e}"


@tool
def press_key(key: str) -> str:
    """
    Presses a special key or key combination.

    Args:
        key: Key to press. Examples: 'enter', 'tab', 'escape', 'cmd+c', 'ctrl+v', 'cmd+tab'
    """
    try:
        if IS_MAC:
            # Map common keys to AppleScript key codes
            key_map = {
                'enter': 'return',
                'tab': 'tab',
                'escape': 'escape',
                'space': 'space',
                'backspace': 'delete',
                'delete': 'forward delete',
                'up': 'up arrow',
                'down': 'down arrow',
                'left': 'left arrow',
                'right': 'right arrow',
            }

            if '+' in key:
                # Key combination like cmd+c
                parts = key.lower().split('+')
                modifiers = []
                main_key = parts[-1]

                for mod in parts[:-1]:
                    if mod in ['cmd', 'command']:
                        modifiers.append('command down')
                    elif mod in ['ctrl', 'control']:
                        modifiers.append('control down')
                    elif mod in ['alt', 'option']:
                        modifiers.append('option down')
                    elif mod == 'shift':
                        modifiers.append('shift down')

                modifier_str = ', '.join(modifiers)
                script = f'''
                tell application "System Events"
                    key code (key code "{main_key}") using {{{modifier_str}}}
                end tell
                '''
                # Simplified: just use keystroke with modifiers
                script = f'''
                tell application "System Events"
                    keystroke "{main_key}" using {{{modifier_str}}}
                end tell
                '''
                subprocess.run(['osascript', '-e', script], check=True)
            else:
                mapped = key_map.get(key.lower(), key)
                script = f'''
                tell application "System Events"
                    key code (key code "{mapped}")
                end tell
                '''
                # Simplified
                if key.lower() == 'enter':
                    script = 'tell application "System Events" to keystroke return'
                elif key.lower() == 'tab':
                    script = 'tell application "System Events" to keystroke tab'
                elif key.lower() == 'escape':
                    script = 'tell application "System Events" to key code 53'
                else:
                    script = f'tell application "System Events" to keystroke "{key}"'
                subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['xdotool', 'key', key], check=True)

        return f"Pressed: {key}"
    except Exception as e:
        return f"Error pressing key: {e}"


@tool
def open_application(app_name: str) -> str:
    """
    Opens an application by name.

    Args:
        app_name: Name of the application (e.g., 'Excel', 'Safari', 'Terminal')
    """
    try:
        if IS_MAC:
            subprocess.run(['open', '-a', app_name], check=True)
        else:
            subprocess.run([app_name.lower()], check=True)

        return f"Opened application: {app_name}"
    except Exception as e:
        return f"Error opening {app_name}: {e}"


@tool
def open_file(file_path: str) -> str:
    """
    Opens a file with its default application.

    Args:
        file_path: Path to the file to open
    """
    try:
        if IS_MAC:
            subprocess.run(['open', file_path], check=True)
        else:
            subprocess.run(['xdg-open', file_path], check=True)

        return f"Opened file: {file_path}"
    except Exception as e:
        return f"Error opening file: {e}"


@tool
def get_active_window() -> str:
    """
    Gets the title of the currently active window.
    Use this to verify which application is in focus.
    """
    try:
        if IS_MAC:
            script = '''
            tell application "System Events"
                set frontApp to name of first application process whose frontmost is true
                set windowTitle to ""
                try
                    set windowTitle to name of front window of application frontApp
                end try
                return frontApp & " - " & windowTitle
            end tell
            '''
            result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)
            return result.stdout.strip()
        else:
            result = subprocess.run(['xdotool', 'getactivewindow', 'getwindowname'], capture_output=True, text=True)
            return result.stdout.strip()
    except Exception as e:
        return f"Error getting active window: {e}"


@tool
def wait_seconds(seconds: float) -> str:
    """
    Waits for the specified number of seconds.
    Use this to wait for applications to load or animations to complete.

    Args:
        seconds: Number of seconds to wait (can be decimal like 0.5)
    """
    import time
    time.sleep(seconds)
    return f"Waited {seconds} seconds"


# ============================================================================
# MOUSE TOOLS
# ============================================================================

@tool
def right_click_at(x: int, y: int) -> str:
    """
    Right-clicks at the specified screen coordinates (x, y).
    Use for context menus.

    Args:
        x: X coordinate on screen
        y: Y coordinate on screen
    """
    try:
        if IS_MAC:
            try:
                subprocess.run(['cliclick', f'rc:{x},{y}'], check=True)
            except FileNotFoundError:
                # Fallback using Quartz
                import Quartz
                event = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventRightMouseDown, (x, y), Quartz.kCGMouseButtonRight)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
                event = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventRightMouseUp, (x, y), Quartz.kCGMouseButtonRight)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
        else:
            subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '3'], check=True)
        return f"Right-clicked at ({x}, {y})"
    except Exception as e:
        return f"Error right-clicking: {e}"


@tool
def mouse_move(x: int, y: int) -> str:
    """
    Moves the mouse cursor to the specified coordinates without clicking.

    Args:
        x: X coordinate on screen
        y: Y coordinate on screen
    """
    try:
        if IS_MAC:
            try:
                subprocess.run(['cliclick', f'm:{x},{y}'], check=True)
            except FileNotFoundError:
                import Quartz
                Quartz.CGWarpMouseCursorPosition((x, y))
        else:
            subprocess.run(['xdotool', 'mousemove', str(x), str(y)], check=True)
        return f"Moved mouse to ({x}, {y})"
    except Exception as e:
        return f"Error moving mouse: {e}"


@tool
def scroll(direction: str, amount: int = 3) -> str:
    """
    Scrolls the screen in the specified direction.

    Args:
        direction: 'up', 'down', 'left', or 'right'
        amount: Number of scroll units (default 3)
    """
    try:
        if IS_MAC:
            try:
                scroll_map = {'up': 'u', 'down': 'd', 'left': 'l', 'right': 'r'}
                direction_char = scroll_map.get(direction.lower(), 'd')
                subprocess.run(['cliclick', f's:{direction_char}:{amount}'], check=True)
            except FileNotFoundError:
                import Quartz
                if direction.lower() in ['up', 'down']:
                    delta = amount * 10 if direction.lower() == 'up' else -amount * 10
                    event = Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitLine, 1, delta)
                    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
        else:
            clicks = ['click', '4'] if direction.lower() == 'up' else ['click', '5']
            for _ in range(amount):
                subprocess.run(['xdotool'] + clicks, check=True)
        return f"Scrolled {direction} by {amount}"
    except Exception as e:
        return f"Error scrolling: {e}"


@tool
def drag(start_x: int, start_y: int, end_x: int, end_y: int) -> str:
    """
    Drags from one point to another (click and hold, move, release).

    Args:
        start_x: Starting X coordinate
        start_y: Starting Y coordinate
        end_x: Ending X coordinate
        end_y: Ending Y coordinate
    """
    try:
        if IS_MAC:
            try:
                subprocess.run(['cliclick', f'dd:{start_x},{start_y}', f'dm:{end_x},{end_y}', f'du:{end_x},{end_y}'], check=True)
            except FileNotFoundError:
                import Quartz
                import time
                event = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventLeftMouseDown, (start_x, start_y), Quartz.kCGMouseButtonLeft)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
                time.sleep(0.1)
                event = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventLeftMouseDragged, (end_x, end_y), Quartz.kCGMouseButtonLeft)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
                time.sleep(0.1)
                event = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventLeftMouseUp, (end_x, end_y), Quartz.kCGMouseButtonLeft)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
        else:
            subprocess.run(['xdotool', 'mousemove', str(start_x), str(start_y), 'mousedown', '1',
                          'mousemove', str(end_x), str(end_y), 'mouseup', '1'], check=True)
        return f"Dragged from ({start_x}, {start_y}) to ({end_x}, {end_y})"
    except Exception as e:
        return f"Error dragging: {e}"


# ============================================================================
# WINDOW MANAGEMENT
# ============================================================================

@tool
def focus_window(app_name: str) -> str:
    """
    Brings the specified application's window to the front.

    Args:
        app_name: Name of the application (e.g., 'Safari', 'Terminal', 'VS Code')
    """
    try:
        if IS_MAC:
            script = f'tell application "{app_name}" to activate'
            subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['wmctrl', '-a', app_name], check=True)
        return f"Focused window: {app_name}"
    except Exception as e:
        return f"Error focusing window: {e}"


@tool
def list_windows() -> str:
    """
    Lists all open windows with their application names and titles.
    """
    try:
        if IS_MAC:
            script = '''
            set windowList to ""
            tell application "System Events"
                set allProcesses to application processes whose visible is true
                repeat with proc in allProcesses
                    set procName to name of proc
                    try
                        set wins to windows of proc
                        repeat with w in wins
                            set winName to name of w
                            set windowList to windowList & procName & " - " & winName & linefeed
                        end repeat
                    end try
                end repeat
            end tell
            return windowList
            '''
            result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)
            return result.stdout.strip() or "No windows found"
        else:
            result = subprocess.run(['wmctrl', '-l'], capture_output=True, text=True)
            return result.stdout.strip()
    except Exception as e:
        return f"Error listing windows: {e}"


@tool
def resize_window(app_name: str, width: int, height: int, x: int = 0, y: int = 0) -> str:
    """
    Resizes and positions a window.

    Args:
        app_name: Name of the application
        width: New width in pixels
        height: New height in pixels
        x: X position (default 0)
        y: Y position (default 0)
    """
    try:
        if IS_MAC:
            script = f'''
            tell application "{app_name}"
                activate
                set bounds of front window to {{{x}, {y}, {x + width}, {y + height}}}
            end tell
            '''
            subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['wmctrl', '-r', app_name, '-e', f'0,{x},{y},{width},{height}'], check=True)
        return f"Resized {app_name} to {width}x{height} at ({x}, {y})"
    except Exception as e:
        return f"Error resizing window: {e}"


@tool
def minimize_window(app_name: str) -> str:
    """
    Minimizes the specified application's window.

    Args:
        app_name: Name of the application
    """
    try:
        if IS_MAC:
            script = f'''
            tell application "{app_name}"
                set miniaturized of front window to true
            end tell
            '''
            subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['wmctrl', '-r', app_name, '-b', 'add,hidden'], check=True)
        return f"Minimized {app_name}"
    except Exception as e:
        return f"Error minimizing window: {e}"


@tool
def maximize_window(app_name: str) -> str:
    """
    Maximizes the specified application's window (fullscreen on Mac).

    Args:
        app_name: Name of the application
    """
    try:
        if IS_MAC:
            script = f'''
            tell application "{app_name}" to activate
            tell application "System Events" to keystroke "f" using {{control down, command down}}
            '''
            subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['wmctrl', '-r', app_name, '-b', 'add,maximized_vert,maximized_horz'], check=True)
        return f"Maximized {app_name}"
    except Exception as e:
        return f"Error maximizing window: {e}"


@tool
def close_window(app_name: str) -> str:
    """
    Closes the front window of an application.

    Args:
        app_name: Name of the application
    """
    try:
        if IS_MAC:
            script = f'''
            tell application "{app_name}"
                close front window
            end tell
            '''
            subprocess.run(['osascript', '-e', script], check=True)
        else:
            subprocess.run(['wmctrl', '-c', app_name], check=True)
        return f"Closed {app_name} window"
    except Exception as e:
        return f"Error closing window: {e}"


# ============================================================================
# FILE SYSTEM TOOLS
# ============================================================================

@tool
def read_file(file_path: str) -> str:
    """
    Reads the contents of a file.

    Args:
        file_path: Absolute or relative path to the file
    """
    try:
        path = os.path.expanduser(file_path)
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if len(content) > 50000:
            return content[:50000] + f"\n\n... (truncated, total {len(content)} chars)"
        return content
    except Exception as e:
        return f"Error reading file: {e}"


@tool
def write_file(file_path: str, content: str) -> str:
    """
    Writes content to a file. Creates the file if it doesn't exist.

    Args:
        file_path: Absolute or relative path to the file
        content: Content to write
    """
    try:
        path = os.path.expanduser(file_path)
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Wrote {len(content)} chars to {file_path}"
    except Exception as e:
        return f"Error writing file: {e}"


@tool
def append_file(file_path: str, content: str) -> str:
    """
    Appends content to a file.

    Args:
        file_path: Path to the file
        content: Content to append
    """
    try:
        path = os.path.expanduser(file_path)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(content)
        return f"Appended {len(content)} chars to {file_path}"
    except Exception as e:
        return f"Error appending to file: {e}"


@tool
def list_files(directory: str, pattern: str = "*") -> str:
    """
    Lists files in a directory with optional glob pattern.

    Args:
        directory: Path to the directory
        pattern: Glob pattern (default "*", use "**/*.py" for recursive)
    """
    import glob
    try:
        path = os.path.expanduser(directory)
        full_pattern = os.path.join(path, pattern)
        files = glob.glob(full_pattern, recursive=True)
        files.sort()
        if not files:
            return f"No files matching '{pattern}' in {directory}"
        if len(files) > 100:
            return "\n".join(files[:100]) + f"\n... and {len(files) - 100} more"
        return "\n".join(files)
    except Exception as e:
        return f"Error listing files: {e}"


@tool
def file_exists(file_path: str) -> str:
    """
    Checks if a file or directory exists.

    Args:
        file_path: Path to check
    """
    path = os.path.expanduser(file_path)
    if os.path.exists(path):
        if os.path.isdir(path):
            return f"Directory exists: {file_path}"
        else:
            size = os.path.getsize(path)
            return f"File exists: {file_path} ({size} bytes)"
    return f"Does not exist: {file_path}"


@tool
def delete_file(file_path: str) -> str:
    """
    Deletes a file.

    Args:
        file_path: Path to the file to delete
    """
    try:
        path = os.path.expanduser(file_path)
        if os.path.isdir(path):
            return f"Cannot delete directory with this tool: {file_path}"
        os.remove(path)
        return f"Deleted: {file_path}"
    except Exception as e:
        return f"Error deleting file: {e}"


@tool
def create_directory(dir_path: str) -> str:
    """
    Creates a directory (and parent directories if needed).

    Args:
        dir_path: Path to the directory to create
    """
    try:
        path = os.path.expanduser(dir_path)
        os.makedirs(path, exist_ok=True)
        return f"Created directory: {dir_path}"
    except Exception as e:
        return f"Error creating directory: {e}"


# ============================================================================
# CLIPBOARD TOOLS
# ============================================================================

@tool
def clipboard_get() -> str:
    """
    Gets the current clipboard contents (text only).
    """
    try:
        if IS_MAC:
            result = subprocess.run(['pbpaste'], capture_output=True, text=True)
            return result.stdout or "(clipboard is empty)"
        else:
            result = subprocess.run(['xclip', '-selection', 'clipboard', '-o'], capture_output=True, text=True)
            return result.stdout or "(clipboard is empty)"
    except Exception as e:
        return f"Error getting clipboard: {e}"


@tool
def clipboard_set(text: str) -> str:
    """
    Sets the clipboard contents.

    Args:
        text: Text to copy to clipboard
    """
    try:
        if IS_MAC:
            process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            process.communicate(text.encode('utf-8'))
        else:
            process = subprocess.Popen(['xclip', '-selection', 'clipboard'], stdin=subprocess.PIPE)
            process.communicate(text.encode('utf-8'))
        return f"Copied {len(text)} chars to clipboard"
    except Exception as e:
        return f"Error setting clipboard: {e}"


# ============================================================================
# TERMINAL / COMMAND EXECUTION
# ============================================================================

@tool
def run_command(command: str, timeout: int = 30) -> str:
    """
    Runs a shell command and returns its output.

    Args:
        command: The shell command to execute
        timeout: Timeout in seconds (default 30)
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]: {result.stderr}"
        if result.returncode != 0:
            output += f"\n[exit code]: {result.returncode}"
        if len(output) > 10000:
            output = output[:10000] + f"\n... (truncated)"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout} seconds"
    except Exception as e:
        return f"Error running command: {e}"


@tool
def run_command_background(command: str) -> str:
    """
    Runs a shell command in the background (non-blocking).

    Args:
        command: The shell command to execute in background
    """
    try:
        subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return f"Started background command: {command}"
    except Exception as e:
        return f"Error starting background command: {e}"


@tool
def get_process_list(filter_text: str = "") -> str:
    """
    Gets a list of running processes.

    Args:
        filter_text: Optional text to filter process names
    """
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        lines = result.stdout.strip().split('\n')
        if filter_text:
            lines = [lines[0]] + [l for l in lines[1:] if filter_text.lower() in l.lower()]
        if len(lines) > 50:
            return "\n".join(lines[:50]) + f"\n... and {len(lines) - 50} more"
        return "\n".join(lines)
    except Exception as e:
        return f"Error getting process list: {e}"


@tool
def kill_process(process_name: str) -> str:
    """
    Kills processes by name.

    Args:
        process_name: Name of the process to kill
    """
    try:
        subprocess.run(['pkill', '-f', process_name], check=True)
        return f"Killed processes matching: {process_name}"
    except subprocess.CalledProcessError:
        return f"No processes found matching: {process_name}"
    except Exception as e:
        return f"Error killing process: {e}"


# ============================================================================
# SCREEN / DISPLAY INFO
# ============================================================================

@tool
def get_screen_size() -> str:
    """
    Gets the screen dimensions (width x height).
    """
    try:
        if IS_MAC:
            script = '''
            tell application "Finder"
                set screenBounds to bounds of window of desktop
                return (item 3 of screenBounds) & "x" & (item 4 of screenBounds)
            end tell
            '''
            result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)
            return f"Screen size: {result.stdout.strip()}"
        else:
            result = subprocess.run(['xrandr'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if '*' in line:
                    return f"Screen size: {line.split()[0]}"
            return "Could not determine screen size"
    except Exception as e:
        return f"Error getting screen size: {e}"


@tool
def get_mouse_position() -> str:
    """
    Gets the current mouse cursor position.
    """
    try:
        if IS_MAC:
            try:
                result = subprocess.run(['cliclick', 'p'], capture_output=True, text=True)
                return f"Mouse position: {result.stdout.strip()}"
            except FileNotFoundError:
                import Quartz
                loc = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
                return f"Mouse position: ({int(loc.x)}, {int(loc.y)})"
        else:
            result = subprocess.run(['xdotool', 'getmouselocation'], capture_output=True, text=True)
            return result.stdout.strip()
    except Exception as e:
        return f"Error getting mouse position: {e}"


@tool
def take_screenshot_region(x: int, y: int, width: int, height: int) -> str:
    """
    Takes a screenshot of a specific region and returns it as base64.

    Args:
        x: X coordinate of top-left corner
        y: Y coordinate of top-left corner
        width: Width of region
        height: Height of region
    """
    try:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            screenshot_path = f.name

        if IS_MAC:
            subprocess.run(['screencapture', '-x', '-R', f'{x},{y},{width},{height}', screenshot_path], check=True)
        else:
            subprocess.run(['import', '-window', 'root', '-crop', f'{width}x{height}+{x}+{y}', screenshot_path], check=True)

        with open(screenshot_path, 'rb') as f:
            img_data = base64.b64encode(f.read()).decode()

        os.unlink(screenshot_path)
        return img_data
    except Exception as e:
        return f"Error taking screenshot region: {e}"
