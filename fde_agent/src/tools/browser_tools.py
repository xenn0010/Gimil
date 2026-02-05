"""
Browser Automation Tools for FDE Agent
Direct browser control for Safari and Chrome on macOS using AppleScript/JavaScript
"""

from langchain_core.tools import tool
import subprocess
import platform
import time

IS_MAC = platform.system() == "Darwin"


@tool
def browser_open_url(url: str, browser: str = "Safari") -> str:
    """
    Opens a URL in the specified browser.

    Args:
        url: The URL to open
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        script = f'''
        tell application "{browser}"
            activate
            if (count of windows) is 0 then
                make new document
            end if
            set URL of current tab of front window to "{url}"
        end tell
        '''
        subprocess.run(['osascript', '-e', script], check=True, capture_output=True)
        time.sleep(2)  # Wait for page to start loading
        return f"Opened {url} in {browser}"
    except Exception as e:
        return f"Error opening URL: {e}"


@tool
def browser_get_page_content(browser: str = "Safari") -> str:
    """
    Gets the text content of the current page in the browser.
    Returns visible text, links, and form fields.

    Args:
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        if browser == "Safari":
            script = '''
            tell application "Safari"
                set pageText to ""
                set pageURL to URL of current tab of front window
                set pageTitle to name of current tab of front window

                -- Get page text and structure using JavaScript
                set jsCode to "
                    (function() {
                        var result = [];
                        result.push('URL: ' + window.location.href);
                        result.push('Title: ' + document.title);
                        result.push('');

                        // Get links
                        var links = document.querySelectorAll('a[href]');
                        result.push('=== LINKS (' + links.length + ') ===');
                        for (var i = 0; i < Math.min(links.length, 30); i++) {
                            var link = links[i];
                            var text = link.innerText.trim().substring(0, 50);
                            if (text) {
                                result.push('[Link] \"' + text + '\" -> ' + link.href);
                            }
                        }
                        result.push('');

                        // Get buttons
                        var buttons = document.querySelectorAll('button, input[type=submit], input[type=button], a.button, a.btn, [role=button]');
                        result.push('=== BUTTONS (' + buttons.length + ') ===');
                        for (var i = 0; i < buttons.length; i++) {
                            var btn = buttons[i];
                            var text = btn.innerText || btn.value || btn.getAttribute('aria-label') || '';
                            text = text.trim().substring(0, 50);
                            if (text) {
                                result.push('[Button] \"' + text + '\"');
                            }
                        }
                        result.push('');

                        // Get form inputs
                        var inputs = document.querySelectorAll('input, textarea, select');
                        result.push('=== FORM FIELDS (' + inputs.length + ') ===');
                        for (var i = 0; i < inputs.length; i++) {
                            var inp = inputs[i];
                            var type = inp.type || inp.tagName.toLowerCase();
                            var name = inp.name || inp.id || '';
                            var placeholder = inp.placeholder || '';
                            var label = '';
                            if (inp.id) {
                                var lbl = document.querySelector('label[for=\"' + inp.id + '\"]');
                                if (lbl) label = lbl.innerText.trim();
                            }
                            result.push('[' + type + '] name=\"' + name + '\" label=\"' + label + '\" placeholder=\"' + placeholder + '\"');
                        }
                        result.push('');

                        // Get main text content (limited)
                        var mainContent = document.body.innerText.substring(0, 2000);
                        result.push('=== PAGE TEXT (first 2000 chars) ===');
                        result.push(mainContent);

                        return result.join('\\n');
                    })()
                "

                set pageContent to do JavaScript jsCode in current tab of front window
                return pageContent
            end tell
            '''
        else:
            # Chrome version
            script = '''
            tell application "Google Chrome"
                set pageContent to ""
                set activeTab to active tab of front window

                set jsCode to "
                    (function() {
                        var result = [];
                        result.push('URL: ' + window.location.href);
                        result.push('Title: ' + document.title);
                        result.push('');

                        var links = document.querySelectorAll('a[href]');
                        result.push('=== LINKS (' + links.length + ') ===');
                        for (var i = 0; i < Math.min(links.length, 30); i++) {
                            var link = links[i];
                            var text = link.innerText.trim().substring(0, 50);
                            if (text) {
                                result.push('[Link] \\\"' + text + '\\\" -> ' + link.href);
                            }
                        }
                        result.push('');

                        var buttons = document.querySelectorAll('button, input[type=submit], input[type=button], a.button, a.btn, [role=button]');
                        result.push('=== BUTTONS (' + buttons.length + ') ===');
                        for (var i = 0; i < buttons.length; i++) {
                            var btn = buttons[i];
                            var text = btn.innerText || btn.value || btn.getAttribute('aria-label') || '';
                            text = text.trim().substring(0, 50);
                            if (text) {
                                result.push('[Button] \\\"' + text + '\\\"');
                            }
                        }
                        result.push('');

                        var inputs = document.querySelectorAll('input, textarea, select');
                        result.push('=== FORM FIELDS (' + inputs.length + ') ===');
                        for (var i = 0; i < inputs.length; i++) {
                            var inp = inputs[i];
                            var type = inp.type || inp.tagName.toLowerCase();
                            var name = inp.name || inp.id || '';
                            var placeholder = inp.placeholder || '';
                            result.push('[' + type + '] name=\\\"' + name + '\\\" placeholder=\\\"' + placeholder + '\\\"');
                        }
                        result.push('');

                        var mainContent = document.body.innerText.substring(0, 2000);
                        result.push('=== PAGE TEXT (first 2000 chars) ===');
                        result.push(mainContent);

                        return result.join('\\n');
                    })()
                "

                set pageContent to execute activeTab javascript jsCode
                return pageContent
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return result.stdout.strip() or "No content found"
        else:
            return f"Error: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Timeout getting page content"
    except Exception as e:
        return f"Error: {e}"


@tool
def browser_click_element(selector: str, browser: str = "Safari") -> str:
    """
    Clicks an element on the page using a CSS selector.

    Args:
        selector: CSS selector for the element (e.g., "button.apply-btn", "#submit", "a[href*=apply]")
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        escaped_selector = selector.replace('"', '\\"')
        js_code = f'''
            (function() {{
                var el = document.querySelector("{escaped_selector}");
                if (el) {{
                    el.click();
                    return "Clicked: " + (el.innerText || el.tagName).substring(0, 50);
                }} else {{
                    return "Element not found: {escaped_selector}";
                }}
            }})()
        '''

        escaped_js = js_code.replace('"', '\\"')
        if browser == "Safari":
            script = f'''
            tell application "Safari"
                set result to do JavaScript "{escaped_js}" in current tab of front window
                return result
            end tell
            '''
        else:
            script = f'''
            tell application "Google Chrome"
                set activeTab to active tab of front window
                set result to execute activeTab javascript "{escaped_js}"
                return result
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        time.sleep(1)  # Wait for click action
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"Error clicking element: {e}"


@tool
def browser_fill_field(selector: str, value: str, browser: str = "Safari") -> str:
    """
    Fills a form field with the specified value.

    Args:
        selector: CSS selector for the input field (e.g., "input[name=email]", "#name-field")
        value: The value to enter into the field
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        escaped_selector = selector.replace('"', '\\"')
        escaped_value = value.replace('"', '\\"').replace('\n', '\\n')
        js_code = f'''
            (function() {{
                var el = document.querySelector("{escaped_selector}");
                if (el) {{
                    el.value = "{escaped_value}";
                    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    return "Filled field with: " + "{escaped_value}".substring(0, 30);
                }} else {{
                    return "Field not found: {escaped_selector}";
                }}
            }})()
        '''

        escaped_js = js_code.replace('"', '\\"')
        if browser == "Safari":
            script = f'''
            tell application "Safari"
                set result to do JavaScript "{escaped_js}" in current tab of front window
                return result
            end tell
            '''
        else:
            script = f'''
            tell application "Google Chrome"
                set activeTab to active tab of front window
                set result to execute activeTab javascript "{escaped_js}"
                return result
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"Error filling field: {e}"


@tool
def browser_select_option(selector: str, value: str, browser: str = "Safari") -> str:
    """
    Selects an option in a dropdown/select field.

    Args:
        selector: CSS selector for the select element
        value: The value or text of the option to select
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        escaped_selector = selector.replace('"', '\\"')
        escaped_value = value.replace('"', '\\"')
        js_code = f'''
            (function() {{
                var el = document.querySelector("{escaped_selector}");
                if (el) {{
                    // Try to find by value first, then by text
                    var found = false;
                    for (var i = 0; i < el.options.length; i++) {{
                        if (el.options[i].value === "{escaped_value}" || el.options[i].text === "{escaped_value}") {{
                            el.selectedIndex = i;
                            found = true;
                            break;
                        }}
                    }}
                    if (found) {{
                        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                        return "Selected: " + el.options[el.selectedIndex].text;
                    }} else {{
                        return "Option not found: {escaped_value}";
                    }}
                }} else {{
                    return "Select element not found: {escaped_selector}";
                }}
            }})()
        '''

        escaped_js = js_code.replace('"', '\\"')
        if browser == "Safari":
            script = f'''
            tell application "Safari"
                set result to do JavaScript "{escaped_js}" in current tab of front window
                return result
            end tell
            '''
        else:
            script = f'''
            tell application "Google Chrome"
                set activeTab to active tab of front window
                set result to execute activeTab javascript "{escaped_js}"
                return result
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"Error selecting option: {e}"


@tool
def browser_scroll(direction: str = "down", amount: int = 500, browser: str = "Safari") -> str:
    """
    Scrolls the page.

    Args:
        direction: "up" or "down" (default: down)
        amount: Pixels to scroll (default: 500)
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        scroll_amount = amount if direction == "down" else -amount
        js_code = f'window.scrollBy(0, {scroll_amount}); "Scrolled {direction} by {amount}px"'

        if browser == "Safari":
            script = f'''
            tell application "Safari"
                set result to do JavaScript "{js_code}" in current tab of front window
                return result
            end tell
            '''
        else:
            script = f'''
            tell application "Google Chrome"
                set activeTab to active tab of front window
                set result to execute activeTab javascript "{js_code}"
                return result
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"Error scrolling: {e}"


@tool
def browser_submit_form(form_selector: str = "form", browser: str = "Safari") -> str:
    """
    Submits a form on the page.

    Args:
        form_selector: CSS selector for the form (default: "form" for first form)
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        escaped_selector = form_selector.replace('"', '\\"')
        js_code = f'''
            (function() {{
                var form = document.querySelector("{escaped_selector}");
                if (form) {{
                    form.submit();
                    return "Form submitted";
                }} else {{
                    return "Form not found: {escaped_selector}";
                }}
            }})()
        '''

        escaped_js = js_code.replace('"', '\\"')
        if browser == "Safari":
            script = f'''
            tell application "Safari"
                set result to do JavaScript "{escaped_js}" in current tab of front window
                return result
            end tell
            '''
        else:
            script = f'''
            tell application "Google Chrome"
                set activeTab to active tab of front window
                set result to execute activeTab javascript "{escaped_js}"
                return result
            end tell
            '''

        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        time.sleep(2)  # Wait for form submission
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"Error submitting form: {e}"


@tool
def browser_wait_for_page_load(timeout: int = 10, browser: str = "Safari") -> str:
    """
    Waits for the page to finish loading.

    Args:
        timeout: Maximum seconds to wait (default: 10)
        browser: Browser name - "Safari" or "Google Chrome" (default: Safari)
    """
    if not IS_MAC:
        return "Browser automation only supported on macOS"

    try:
        start = time.time()
        while time.time() - start < timeout:
            js_code = 'document.readyState'

            if browser == "Safari":
                script = f'''
                tell application "Safari"
                    set state to do JavaScript "{js_code}" in current tab of front window
                    return state
                end tell
                '''
            else:
                script = f'''
                tell application "Google Chrome"
                    set activeTab to active tab of front window
                    set state to execute activeTab javascript "{js_code}"
                    return state
                end tell
                '''

            result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and "complete" in result.stdout:
                return f"Page loaded (took {time.time() - start:.1f}s)"
            time.sleep(0.5)

        return f"Timeout waiting for page load after {timeout}s"
    except Exception as e:
        return f"Error waiting for page load: {e}"
