"""
Browser-Use Integration for FDE Agent

Uses browser-use library for proper browser automation with LLM vision.
https://github.com/browser-use/browser-use
"""

import asyncio
from typing import Optional
from langchain_core.tools import tool

# browser-use imports
from browser_use import Agent, Browser, BrowserConfig
from browser_use.browser.context import BrowserContextConfig


async def run_browser_task(task: str, url: Optional[str] = None, max_steps: int = 20) -> str:
    """
    Run a browser automation task using browser-use.

    Args:
        task: Natural language description of what to do
        url: Optional starting URL
        max_steps: Maximum number of actions

    Returns:
        Result of the task
    """
    from src.core.llm import ChatCWM
    from src.core.config import settings

    # Use CWM as the LLM
    llm = ChatCWM(
        base_url=settings.CWM_URL,
        model_name="facebook/cwm",
        temperature=0,
        max_tokens=4096,
    )

    # Configure browser
    browser_config = BrowserConfig(
        headless=False,  # Show browser window
        disable_security=True,
    )

    context_config = BrowserContextConfig(
        wait_for_network_idle_page_load_time=3.0,
        maximum_wait_page_load_time=10.0,
    )

    browser = Browser(config=browser_config)

    try:
        # Create agent
        agent = Agent(
            task=task,
            llm=llm,
            browser=browser,
            browser_context=await browser.new_context(config=context_config),
            max_actions_per_step=3,
        )

        # Navigate to URL if provided
        if url:
            await agent.browser_context.get_current_page()
            page = await agent.browser_context.get_current_page()
            await page.goto(url)

        # Run the task
        result = await agent.run(max_steps=max_steps)

        return f"Task completed. Result: {result}"

    except Exception as e:
        return f"Browser task error: {str(e)}"
    finally:
        await browser.close()


@tool
def browser_task(task: str, url: str = "https://google.com") -> str:
    """
    Execute a browser automation task using AI vision.
    The agent can see and interact with web pages intelligently.

    Args:
        task: What you want to do (e.g., "Search for Python tutorials")
        url: Starting URL (default: google.com)

    Returns:
        Result of the task
    """
    return asyncio.run(run_browser_task(task, url))


@tool
def lovable_create(prompt: str) -> str:
    """
    Create a website using Lovable AI.
    Opens lovable.dev and uses the prompt to generate a website.

    Args:
        prompt: Description of the website to build

    Returns:
        Status and result URL
    """
    task = f"""
    Go to https://lovable.dev

    If there's a login page or 'Get Started' button, click it.
    If already on the main page, find the prompt input field.

    Enter this prompt in the input field:
    {prompt}

    Click the submit/generate button.

    Wait for the website to be generated (may take 30-60 seconds).

    Report the final URL and what was created.
    """

    return asyncio.run(run_browser_task(task, "https://lovable.dev", max_steps=30))


# Simple sync wrapper for testing
def test_browser_use():
    """Quick test of browser-use."""
    result = asyncio.run(run_browser_task(
        task="Go to google.com and search for 'browser-use python'",
        url="https://google.com",
        max_steps=5
    ))
    print(result)


if __name__ == "__main__":
    test_browser_use()
