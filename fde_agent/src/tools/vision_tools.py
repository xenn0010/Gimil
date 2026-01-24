"""
Vision tools for FDE Agent
Enables the agent to see and interact with UIs
"""

from langchain_core.tools import tool
import httpx
import base64
from typing import Optional

VISION_API_URL = "http://165.245.133.196:8081"


@tool
def parse_screenshot(image_base64: str) -> str:
    """
    Parse a screenshot to detect all interactive UI elements.
    Returns element IDs, labels, types, positions and click coordinates.

    Args:
        image_base64: Base64-encoded screenshot image

    Returns:
        Text listing all detected UI elements
    """
    with httpx.Client(timeout=120) as client:
        resp = client.post(
            f"{VISION_API_URL}/v1/vision/parse",
            json={"image_base64": image_base64}
        )
        resp.raise_for_status()
        data = resp.json()

    return data.get("elements_text", f"Found {len(data.get('elements', []))} elements")


@tool
def find_element_to_click(image_base64: str, task: str) -> str:
    """
    Analyze a screenshot and determine which element to click for a given task.

    Args:
        image_base64: Base64-encoded screenshot image
        task: Natural language description of what to do (e.g., "Click Settings")

    Returns:
        Element ID, label, and coordinates to click
    """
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


@tool
def describe_screen(image_base64: str) -> str:
    """
    Get a high-level description of what's on the screen.

    Args:
        image_base64: Base64-encoded screenshot image

    Returns:
        Natural language description of the screen
    """
    with httpx.Client(timeout=120) as client:
        resp = client.post(
            f"{VISION_API_URL}/v1/vision/describe",
            json={"image_base64": image_base64}
        )
        resp.raise_for_status()
        return resp.json().get("description", "No description available")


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
