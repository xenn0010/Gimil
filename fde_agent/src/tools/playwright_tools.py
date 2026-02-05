"""
Playwright Browser Tools for FDE Agent

Direct browser automation using Playwright - no external API keys needed.
Works with any LLM including CWM.
"""

import asyncio
import base64
from typing import Optional, List, Dict
from playwright.async_api import async_playwright, Page, Browser
from langchain_core.tools import tool


class PlaywrightBrowser:
    """Singleton browser manager."""
    _instance = None
    _browser: Optional[Browser] = None
    _page: Optional[Page] = None

    @classmethod
    async def get_browser(cls) -> Browser:
        if cls._browser is None:
            playwright = await async_playwright().start()
            cls._browser = await playwright.chromium.launch(headless=False)
        return cls._browser

    @classmethod
    async def get_page(cls) -> Page:
        if cls._page is None:
            browser = await cls.get_browser()
            cls._page = await browser.new_page()
        return cls._page

    @classmethod
    async def close(cls):
        if cls._browser:
            await cls._browser.close()
            cls._browser = None
            cls._page = None


async def _goto(url: str) -> str:
    """Navigate to URL."""
    page = await PlaywrightBrowser.get_page()
    await page.goto(url, wait_until="domcontentloaded")
    await page.wait_for_timeout(2000)
    return f"Navigated to {url}"


async def _get_page_info() -> Dict:
    """Get current page info."""
    page = await PlaywrightBrowser.get_page()

    # Get page details
    url = page.url
    title = await page.title()

    # Get buttons
    buttons = await page.query_selector_all("button, [role='button'], a.btn, .button")
    button_texts = []
    for btn in buttons[:20]:
        text = await btn.inner_text()
        if text.strip():
            button_texts.append(text.strip()[:50])

    # Get inputs
    inputs = await page.query_selector_all("input, textarea")
    input_info = []
    for inp in inputs[:20]:
        placeholder = await inp.get_attribute("placeholder") or ""
        name = await inp.get_attribute("name") or ""
        inp_type = await inp.get_attribute("type") or "text"
        input_info.append(f"{inp_type}: {placeholder or name}")

    # Get links
    links = await page.query_selector_all("a[href]")
    link_texts = []
    for link in links[:20]:
        text = await link.inner_text()
        if text.strip():
            link_texts.append(text.strip()[:50])

    # Get visible text
    body_text = await page.inner_text("body")
    visible_text = body_text[:2000] if body_text else ""

    return {
        "url": url,
        "title": title,
        "buttons": button_texts,
        "inputs": input_info,
        "links": link_texts,
        "text_preview": visible_text
    }


async def _click_element(selector: str) -> str:
    """Click element by selector."""
    page = await PlaywrightBrowser.get_page()
    try:
        await page.click(selector, timeout=5000)
        await page.wait_for_timeout(1000)
        return f"Clicked: {selector}"
    except Exception as e:
        return f"Click failed: {e}"


async def _click_text(text: str) -> str:
    """Click element containing text."""
    page = await PlaywrightBrowser.get_page()
    try:
        await page.get_by_text(text, exact=False).first.click(timeout=5000)
        await page.wait_for_timeout(1000)
        return f"Clicked text: {text}"
    except Exception as e:
        return f"Click text failed: {e}"


async def _fill_input(selector: str, value: str) -> str:
    """Fill an input field."""
    page = await PlaywrightBrowser.get_page()
    try:
        await page.fill(selector, value, timeout=5000)
        return f"Filled {selector} with: {value[:50]}..."
    except Exception as e:
        return f"Fill failed: {e}"


async def _type_in_focused(text: str) -> str:
    """Type text in currently focused element."""
    page = await PlaywrightBrowser.get_page()
    try:
        await page.keyboard.type(text, delay=50)
        return f"Typed: {text[:50]}..."
    except Exception as e:
        return f"Type failed: {e}"


async def _press_key(key: str) -> str:
    """Press a keyboard key."""
    page = await PlaywrightBrowser.get_page()
    try:
        await page.keyboard.press(key)
        return f"Pressed: {key}"
    except Exception as e:
        return f"Key press failed: {e}"


async def _screenshot() -> str:
    """Take screenshot and return base64."""
    page = await PlaywrightBrowser.get_page()
    screenshot = await page.screenshot()
    b64 = base64.b64encode(screenshot).decode()
    return f"Screenshot taken ({len(screenshot)} bytes)"


async def _wait(seconds: float) -> str:
    """Wait for specified seconds."""
    page = await PlaywrightBrowser.get_page()
    await page.wait_for_timeout(int(seconds * 1000))
    return f"Waited {seconds} seconds"


# Tool wrappers
@tool
def browser_goto(url: str) -> str:
    """
    Navigate to a URL in the browser.

    Args:
        url: The URL to navigate to
    """
    return asyncio.run(_goto(url))


@tool
def browser_page_info() -> str:
    """
    Get information about the current page including buttons, inputs, links, and text.
    Use this to understand what's on the page before interacting.
    """
    info = asyncio.run(_get_page_info())
    result = [
        f"URL: {info['url']}",
        f"Title: {info['title']}",
        "",
        f"BUTTONS ({len(info['buttons'])}):",
        *[f"  - {b}" for b in info['buttons'][:10]],
        "",
        f"INPUTS ({len(info['inputs'])}):",
        *[f"  - {i}" for i in info['inputs'][:10]],
        "",
        f"LINKS ({len(info['links'])}):",
        *[f"  - {l}" for l in info['links'][:10]],
        "",
        "PAGE TEXT (preview):",
        info['text_preview'][:500]
    ]
    return "\n".join(result)


@tool
def browser_click(selector: str) -> str:
    """
    Click an element by CSS selector.

    Args:
        selector: CSS selector like 'button', '.class', '#id', etc.
    """
    return asyncio.run(_click_element(selector))


@tool
def browser_click_text(text: str) -> str:
    """
    Click an element that contains specific text.

    Args:
        text: The text to find and click
    """
    return asyncio.run(_click_text(text))


@tool
def browser_fill(selector: str, value: str) -> str:
    """
    Fill an input field with text.

    Args:
        selector: CSS selector for the input
        value: Text to enter
    """
    return asyncio.run(_fill_input(selector, value))


@tool
def browser_type(text: str) -> str:
    """
    Type text into the currently focused element.

    Args:
        text: Text to type
    """
    return asyncio.run(_type_in_focused(text))


@tool
def browser_press(key: str) -> str:
    """
    Press a keyboard key like Enter, Tab, Escape, etc.

    Args:
        key: Key name (Enter, Tab, Escape, ArrowDown, etc.)
    """
    return asyncio.run(_press_key(key))


@tool
def browser_wait(seconds: float = 2.0) -> str:
    """
    Wait for a specified number of seconds.

    Args:
        seconds: Number of seconds to wait
    """
    return asyncio.run(_wait(seconds))


@tool
def browser_screenshot() -> str:
    """
    Take a screenshot of the current page.
    """
    return asyncio.run(_screenshot())


@tool
def browser_close() -> str:
    """
    Close the browser.
    """
    asyncio.run(PlaywrightBrowser.close())
    return "Browser closed"


# All tools for export
PLAYWRIGHT_TOOLS = [
    browser_goto,
    browser_page_info,
    browser_click,
    browser_click_text,
    browser_fill,
    browser_type,
    browser_press,
    browser_wait,
    browser_screenshot,
    browser_close,
]


# Quick test
if __name__ == "__main__":
    print("Testing Playwright tools...")

    print(browser_goto.invoke({"url": "https://lovable.dev"}))
    print(browser_page_info.invoke({}))
    print(browser_close.invoke({}))
