"""
Lovable AI Integration Tool

Uses browser automation to create websites via lovable.dev
Since Lovable has no public API, we automate the web interface.
"""

import time
import subprocess
import json
from typing import Optional
from langchain_core.tools import tool


def run_applescript(script: str) -> str:
    """Run AppleScript and return result."""
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.stdout.strip() or result.stderr.strip()
    except Exception as e:
        return f"Error: {e}"


def open_url_in_chrome(url: str) -> str:
    """Open URL in Chrome."""
    script = f'''
    tell application "Google Chrome"
        activate
        if (count of windows) = 0 then
            make new window
        end if
        set URL of active tab of window 1 to "{url}"
    end tell
    '''
    return run_applescript(script)


def type_text(text: str) -> str:
    """Type text in focused element."""
    # Escape special characters for AppleScript
    escaped = text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    script = f'''
    tell application "System Events"
        keystroke "{escaped}"
    end tell
    '''
    return run_applescript(script)


def click_element(element_desc: str) -> str:
    """Click an element using accessibility."""
    script = f'''
    tell application "System Events"
        tell process "Google Chrome"
            click {element_desc}
        end tell
    end tell
    '''
    return run_applescript(script)


def press_key(key: str, modifier: str = None) -> str:
    """Press a key with optional modifier."""
    if modifier:
        script = f'''
        tell application "System Events"
            keystroke "{key}" using {modifier} down
        end tell
        '''
    else:
        script = f'''
        tell application "System Events"
            key code {key}
        end tell
        '''
    return run_applescript(script)


def get_chrome_url() -> str:
    """Get current Chrome URL."""
    script = '''
    tell application "Google Chrome"
        return URL of active tab of window 1
    end tell
    '''
    return run_applescript(script)


def get_chrome_page_text() -> str:
    """Get text content from Chrome page."""
    script = '''
    tell application "Google Chrome"
        return execute active tab of window 1 javascript "document.body.innerText.substring(0, 5000)"
    end tell
    '''
    return run_applescript(script)


def chrome_js(js_code: str) -> str:
    """Execute JavaScript in Chrome."""
    escaped = js_code.replace('\\', '\\\\').replace('"', '\\"')
    script = f'''
    tell application "Google Chrome"
        return execute active tab of window 1 javascript "{escaped}"
    end tell
    '''
    return run_applescript(script)


@tool
def lovable_open() -> str:
    """
    Open Lovable.dev in Chrome browser.
    This is step 1 - opens the Lovable website.

    Returns:
        Status message
    """
    result = open_url_in_chrome("https://lovable.dev")
    time.sleep(3)  # Wait for page load
    return f"Opened lovable.dev in Chrome. {result}"


@tool
def lovable_create_project(prompt: str) -> str:
    """
    Create a new project on Lovable with the given prompt.
    Must call lovable_open first.

    Args:
        prompt: Description of the website/app to build

    Returns:
        Status of project creation
    """
    time.sleep(2)

    # Try clicking the main prompt area using Chrome JS
    result = chrome_js("""
        var input = document.querySelector('textarea') ||
                   document.querySelector('input[type=text]') ||
                   document.querySelector('[contenteditable=true]');
        if (input) {
            input.focus();
            input.click();
            'Found input';
        } else {
            'No input found';
        }
    """)
    time.sleep(1)

    # Type the prompt
    type_text(prompt)
    time.sleep(1)

    # Press Enter to submit
    press_key("36")  # Return key

    return f"Submitted prompt to Lovable: '{prompt[:100]}...'. Wait for generation."


@tool
def lovable_wait_for_generation(timeout_seconds: int = 120) -> str:
    """
    Wait for Lovable to finish generating the project.

    Args:
        timeout_seconds: How long to wait (default 120s)

    Returns:
        Status when generation completes or times out
    """
    start = time.time()

    while time.time() - start < timeout_seconds:
        # Check page content for completion indicators
        page_text = get_chrome_page_text()

        if "Preview" in page_text or "Open in" in page_text or "Deploy" in page_text:
            return "Generation complete! Project is ready."

        if "error" in page_text.lower() and "try again" in page_text.lower():
            return f"Generation failed. Page says: {page_text[:500]}"

        time.sleep(5)  # Check every 5 seconds

    return f"Timeout after {timeout_seconds}s. Check Chrome manually."


@tool
def lovable_get_project_url() -> str:
    """
    Get the URL of the created Lovable project.
    Call after generation is complete.

    Returns:
        The project URL
    """
    url = get_chrome_url()
    return f"Current Lovable URL: {url}"


@tool
def lovable_screenshot() -> str:
    """
    Take a screenshot of the current Lovable page.

    Returns:
        Path to the screenshot
    """
    screenshot_path = "/tmp/lovable_screenshot.png"
    subprocess.run(["screencapture", "-x", screenshot_path], timeout=10)
    return f"Screenshot saved to {screenshot_path}"


# Convenience function that does it all
@tool
def lovable_build_website(description: str) -> str:
    """
    Build a complete website using Lovable AI (via Chrome).
    This opens Lovable, enters your prompt, and waits for generation.

    Args:
        description: Detailed description of the website to build

    Returns:
        Status and project URL when complete
    """
    steps = []

    # Step 1: Open Lovable in Chrome
    steps.append("Opening lovable.dev in Chrome...")
    open_url_in_chrome("https://lovable.dev")
    time.sleep(4)

    # Step 2: Check page loaded
    page_text = get_chrome_page_text()
    steps.append(f"Page loaded. Content preview: {page_text[:200]}...")

    # Step 3: Find and focus the prompt input
    result = chrome_js("""
        var selectors = [
            'textarea',
            'input[placeholder*="build"]',
            'input[placeholder*="create"]',
            'input[placeholder*="describe"]',
            '[data-testid="prompt-input"]',
            '.prompt-input',
            'input[type="text"]'
        ];
        for (var s of selectors) {
            var el = document.querySelector(s);
            if (el) {
                el.focus();
                el.value = '';
                return 'Found: ' + s;
            }
        }
        return 'No input found';
    """)
    steps.append(f"Input search: {result}")
    time.sleep(1)

    # Step 4: Type the prompt
    type_text(description)
    steps.append("Typed prompt")
    time.sleep(1)

    # Step 5: Submit
    press_key("36")  # Enter
    steps.append("Submitted prompt")

    # Step 6: Wait for generation (up to 2 minutes)
    steps.append("Waiting for generation...")
    time.sleep(10)  # Initial wait

    for i in range(12):  # Check every 10 seconds for 2 minutes
        page_text = get_chrome_page_text()
        current_url = get_chrome_url()

        if "lovable.dev/projects/" in current_url:
            steps.append(f"Project created! URL: {current_url}")
            break

        if "preview" in page_text.lower() or "deploy" in page_text.lower():
            steps.append("Generation appears complete")
            break

        time.sleep(10)

    final_url = get_chrome_url()

    return "\n".join([
        "=== Lovable Build Report ===",
        *steps,
        f"Final URL: {final_url}",
        "Check Chrome for the result."
    ])


# Export tools for FDE agent
LOVABLE_TOOLS = [
    lovable_open,
    lovable_create_project,
    lovable_wait_for_generation,
    lovable_get_project_url,
    lovable_screenshot,
    lovable_build_website
]
