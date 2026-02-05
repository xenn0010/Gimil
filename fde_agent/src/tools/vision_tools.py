"""
Vision tools for FDE Agent
Enables the agent to see and interact with UIs

Supports two backends:
1. External Vision API (if available at VISION_API_URL)
2. macOS Accessibility APIs (fallback - no vision model needed)
"""

from langchain_core.tools import tool
import httpx
import base64
import subprocess
import platform
from typing import Optional, Dict, Any

VISION_API_URL = "http://165.245.133.196:8081"
IS_MAC = platform.system() == "Darwin"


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

            -- Get static text
            try
                set texts to static texts of frontWindow
                repeat with txt in texts
                    try
                        set txtValue to value of txt
                        set txtPos to position of txt
                        if txtValue is not "" then
                            set allElements to allElements & "[Text] '" & txtValue & "' at (" & (item 1 of txtPos) & ", " & (item 2 of txtPos) & ")" & linefeed
                        end if
                    end try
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


def _find_element_macos(task: str) -> dict:
    """Use macOS accessibility to find an element for a task."""
    if not IS_MAC:
        return {"error": "macOS accessibility not available"}

    # Get all elements first
    elements_text = _get_macos_ui_elements()

    # Parse for matching element
    task_lower = task.lower()
    lines = elements_text.split('\n')

    for line in lines:
        # Check if this line matches the task
        line_lower = line.lower()

        # Extract element info
        if '[button]' in line_lower or '[link]' in line_lower:
            # Look for task keywords in element name
            for keyword in task_lower.split():
                if keyword in line_lower:
                    # Extract coordinates
                    try:
                        coords_start = line.index('(') + 1
                        coords_end = line.index(')')
                        coords = line[coords_start:coords_end].split(',')
                        x, y = int(coords[0].strip()), int(coords[1].strip())
                        return {
                            "found": True,
                            "element": line.strip(),
                            "x": x,
                            "y": y,
                            "coordinates": [x, y]
                        }
                    except:
                        continue

        elif '[textfield' in line_lower:
            # For text input tasks, find text fields
            if any(kw in task_lower for kw in ['enter', 'type', 'input', 'fill', 'field', 'name', 'email', 'password']):
                try:
                    coords_start = line.index('at (') + 4
                    coords_end = line.index(')', coords_start)
                    coords = line[coords_start:coords_end].split(',')
                    x, y = int(coords[0].strip()), int(coords[1].strip())
                    return {
                        "found": True,
                        "element": line.strip(),
                        "x": x,
                        "y": y,
                        "coordinates": [x, y]
                    }
                except:
                    continue

    return {"found": False, "error": f"Could not find element for: {task}"}


@tool
def parse_screenshot(image_base64: str = "") -> str:
    """
    Parse a screenshot to detect all interactive UI elements.
    On macOS, can use accessibility APIs as fallback if vision API unavailable.

    Args:
        image_base64: Base64-encoded screenshot image (optional on macOS)

    Returns:
        Text listing all detected UI elements
    """
    # Try vision API first
    if _check_vision_api():
        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(
                    f"{VISION_API_URL}/v1/vision/parse",
                    json={"image_base64": image_base64}
                )
                resp.raise_for_status()
                data = resp.json()
            return data.get("elements_text", f"Found {len(data.get('elements', []))} elements")
        except Exception as e:
            pass  # Fall through to macOS fallback

    # Fallback to macOS accessibility
    if IS_MAC:
        return _get_macos_ui_elements()

    return "Vision API not available and no macOS fallback"


@tool
def find_element_to_click(image_base64: str = "", task: str = "") -> str:
    """
    Analyze a screenshot and determine which element to click for a given task.
    On macOS, can use accessibility APIs as fallback if vision API unavailable.

    Args:
        image_base64: Base64-encoded screenshot image (optional on macOS)
        task: Natural language description of what to do (e.g., "Click Settings")

    Returns:
        Element ID, label, and coordinates to click
    """
    # Try vision API first
    if _check_vision_api():
        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(
                    f"{VISION_API_URL}/v1/vision/act",
                    json={"image_base64": image_base64, "task": task}
                )
                resp.raise_for_status()
                data = resp.json()

            if not data.get("element_id"):
                return f"Could not find element for task: {task}"

            return (
                f"Task: {data['task']}\n"
                f"Click Element: [{data['element_id']}] {data.get('label', '(unlabeled)')}\n"
                f"Coordinates: ({data['coordinates'][0]}, {data['coordinates'][1]})"
            )
        except Exception as e:
            pass  # Fall through to macOS fallback

    # Fallback to macOS accessibility
    if IS_MAC:
        result = _find_element_macos(task)
        if result.get("found"):
            return (
                f"Task: {task}\n"
                f"Element: {result['element']}\n"
                f"Coordinates: ({result['x']}, {result['y']})"
            )
        return result.get("error", f"Could not find element for: {task}")

    return "Vision API not available and no macOS fallback"


@tool
def describe_screen(image_base64: str = "") -> str:
    """
    Get a high-level description of what's on the screen.
    On macOS, can use accessibility APIs as fallback if vision API unavailable.

    Args:
        image_base64: Base64-encoded screenshot image (optional on macOS)

    Returns:
        Natural language description of the screen
    """
    # Try vision API first
    if _check_vision_api():
        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(
                    f"{VISION_API_URL}/v1/vision/describe",
                    json={"image_base64": image_base64}
                )
                resp.raise_for_status()
                return resp.json().get("description", "No description available")
        except Exception as e:
            pass  # Fall through to macOS fallback

    # Fallback to macOS accessibility
    if IS_MAC:
        elements = _get_macos_ui_elements()
        # Parse elements to create a description
        lines = elements.split('\n')
        app_name = ""
        window_title = ""
        element_summary = []

        for line in lines:
            if line.startswith("Application:"):
                app_name = line.replace("Application:", "").strip()
            elif line.startswith("Window:"):
                window_title = line.replace("Window:", "").strip()
            elif line.startswith("["):
                element_summary.append(line.strip())

        description = f"Currently viewing: {app_name}"
        if window_title:
            description += f" - {window_title}"
        description += f"\n\nFound {len(element_summary)} UI elements:\n"
        description += "\n".join(element_summary[:20])  # First 20 elements
        if len(element_summary) > 20:
            description += f"\n... and {len(element_summary) - 20} more elements"

        return description

    return "Vision API not available and no macOS fallback"


@tool
def capture_and_parse_url(url: str) -> str:
    """
    Capture a screenshot of a URL and parse its UI elements.
    Requires playwright to be available in the sandbox.

    Args:
        url: The URL to capture and analyze

    Returns:
        List of detected UI elements with their positions
    """
    # This would integrate with the sandbox to capture screenshots
    # For now, return instruction to use sandbox
    return (
        f"To capture {url}, run in sandbox:\n"
        f"playwright screenshot {url} /tmp/screenshot.png\n"
        f"Then use parse_screenshot with the base64-encoded image"
    )


# ============================================================================
# ADVANCED VISION TOOLS
# ============================================================================

@tool
def find_text_on_screen(image_base64: str, search_text: str) -> str:
    """
    Find specific text on screen and return its coordinates.
    Uses OCR to locate text in the screenshot.

    Args:
        image_base64: Base64-encoded screenshot image
        search_text: Text to find on screen

    Returns:
        Coordinates where the text was found, or error if not found
    """
    try:
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{VISION_API_URL}/v1/vision/find_text",
                json={"image_base64": image_base64, "text": search_text}
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("found"):
            return (
                f"Found '{search_text}' at coordinates: ({data['x']}, {data['y']})\n"
                f"Bounding box: ({data.get('x1', 0)}, {data.get('y1', 0)}) to ({data.get('x2', 0)}, {data.get('y2', 0)})"
            )
        return f"Text '{search_text}' not found on screen"
    except Exception as e:
        return f"Error finding text: {e}"


@tool
def wait_for_text(search_text: str, timeout: int = 30, interval: float = 1.0) -> str:
    """
    Wait for specific text to appear on screen.
    Takes screenshots periodically until text is found or timeout.

    Args:
        search_text: Text to wait for
        timeout: Maximum seconds to wait (default 30)
        interval: Seconds between checks (default 1.0)

    Returns:
        Coordinates when found, or timeout message
    """
    import time
    import subprocess
    import tempfile
    import os

    start_time = time.time()

    while time.time() - start_time < timeout:
        # Take screenshot
        try:
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                screenshot_path = f.name

            subprocess.run(['screencapture', '-x', screenshot_path], check=True)

            with open(screenshot_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode()

            os.unlink(screenshot_path)

            # Check for text
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{VISION_API_URL}/v1/vision/find_text",
                    json={"image_base64": img_data, "text": search_text}
                )
                resp.raise_for_status()
                data = resp.json()

            if data.get("found"):
                elapsed = time.time() - start_time
                return (
                    f"Found '{search_text}' after {elapsed:.1f}s\n"
                    f"Coordinates: ({data['x']}, {data['y']})"
                )

        except Exception as e:
            pass  # Continue waiting

        time.sleep(interval)

    return f"Timeout: '{search_text}' not found after {timeout}s"


@tool
def wait_for_element(task: str, timeout: int = 30, interval: float = 1.0) -> str:
    """
    Wait for a UI element to appear on screen.
    Takes screenshots periodically until element is found or timeout.

    Args:
        task: Description of element to find (e.g., "Save button", "Login form")
        timeout: Maximum seconds to wait (default 30)
        interval: Seconds between checks (default 1.0)

    Returns:
        Element coordinates when found, or timeout message
    """
    import time
    import subprocess
    import tempfile
    import os

    start_time = time.time()

    while time.time() - start_time < timeout:
        try:
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                screenshot_path = f.name

            subprocess.run(['screencapture', '-x', screenshot_path], check=True)

            with open(screenshot_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode()

            os.unlink(screenshot_path)

            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{VISION_API_URL}/v1/vision/act",
                    json={"image_base64": img_data, "task": task}
                )
                resp.raise_for_status()
                data = resp.json()

            if data.get("element_id"):
                elapsed = time.time() - start_time
                return (
                    f"Found element after {elapsed:.1f}s\n"
                    f"Element: [{data['element_id']}] {data.get('label', '')}\n"
                    f"Coordinates: ({data['coordinates'][0]}, {data['coordinates'][1]})"
                )

        except Exception as e:
            pass

        time.sleep(interval)

    return f"Timeout: element '{task}' not found after {timeout}s"


@tool
def extract_text_from_screen(image_base64: str) -> str:
    """
    Extract all visible text from a screenshot using OCR.

    Args:
        image_base64: Base64-encoded screenshot image

    Returns:
        All text found on screen
    """
    try:
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{VISION_API_URL}/v1/vision/ocr",
                json={"image_base64": image_base64}
            )
            resp.raise_for_status()
            data = resp.json()

        return data.get("text", "No text found")
    except Exception as e:
        return f"Error extracting text: {e}"


@tool
def compare_screenshots(image1_base64: str, image2_base64: str) -> str:
    """
    Compare two screenshots to detect changes.
    Useful for verifying actions completed.

    Args:
        image1_base64: First screenshot (before)
        image2_base64: Second screenshot (after)

    Returns:
        Description of changes detected
    """
    try:
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{VISION_API_URL}/v1/vision/compare",
                json={"image1_base64": image1_base64, "image2_base64": image2_base64}
            )
            resp.raise_for_status()
            data = resp.json()

        return data.get("changes", "No significant changes detected")
    except Exception as e:
        return f"Error comparing screenshots: {e}"


@tool
def get_element_coordinates(image_base64: str, element_description: str) -> str:
    """
    Get the click coordinates for a described UI element.
    More direct than find_element_to_click - just returns coordinates.

    Args:
        image_base64: Base64-encoded screenshot image
        element_description: Description of the element (e.g., "red button", "search box")

    Returns:
        x,y coordinates for clicking, or error
    """
    try:
        with httpx.Client(timeout=120) as client:
            resp = client.post(
                f"{VISION_API_URL}/v1/vision/act",
                json={"image_base64": image_base64, "task": f"Click {element_description}"}
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("coordinates"):
            return f"{data['coordinates'][0]},{data['coordinates'][1]}"
        return f"Element not found: {element_description}"
    except Exception as e:
        return f"Error: {e}"
