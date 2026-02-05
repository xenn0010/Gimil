"""
CWM Vision MCP Server
Exposes visual workflow tools via FastMCP for other agents
"""

from fastmcp import FastMCP
from pydantic import BaseModel, Field
from typing import List, Optional
import base64
import httpx

mcp = FastMCP(
    "CWM Vision",
    description="Visual UI understanding + workflow extraction using CWM + OmniParser"
)

# Config
CWM_SERVER = "http://165.245.133.196:8080"


class UIElement(BaseModel):
    id: int
    label: Optional[str]
    type: str
    position: str
    center: List[int]
    confidence: float


# --- Tools ---

@mcp.tool()
async def parse_screenshot(image_base64: str) -> str:
    """
    Parse a screenshot to detect all interactive UI elements.
    Returns element IDs, labels, positions, and click coordinates.
    """
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{CWM_SERVER}/v1/vision/parse",
            json={"image_base64": image_base64}
        )
        data = resp.json()

    lines = [f"Screen: {data['resolution'][0]}x{data['resolution'][1]}"]
    lines.append(f"Found {len(data['elements'])} elements:\n")

    for el in data["elements"]:
        label = f'"{el["label"]}"' if el.get("label") else "(unlabeled)"
        lines.append(
            f"[{el['id']}] {label} - {el['type']} at {el['position']} "
            f"click:({el['center'][0]},{el['center'][1]})"
        )

    return "\n".join(lines)


@mcp.tool()
async def find_element(image_base64: str, task: str) -> str:
    """
    Find which UI element to click for a given task.

    Args:
        image_base64: Screenshot as base64
        task: What you want to do (e.g. "Click Settings", "Open File menu")

    Returns:
        Element ID and coordinates to click
    """
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{CWM_SERVER}/v1/vision/act",
            json={"image_base64": image_base64, "task": task}
        )
        data = resp.json()

    if not data.get("element_id"):
        return f"Could not find element for: {task}"

    return (
        f"Task: {data['task']}\n"
        f"Click: [{data['element_id']}] {data.get('label', '')}\n"
        f"Coordinates: ({data['coordinates'][0]}, {data['coordinates'][1]})"
    )


@mcp.tool()
async def describe_screen(image_base64: str) -> str:
    """
    Get a high-level description of what's on screen.
    """
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{CWM_SERVER}/v1/vision/describe",
            json={"image_base64": image_base64}
        )
        return resp.json().get("description", "No description")


@mcp.tool()
async def reason_about_ui(image_base64: str, question: str) -> str:
    """
    Ask CWM to reason about the UI.

    Args:
        image_base64: Screenshot as base64
        question: Question about the UI (e.g. "How do I save a file?")
    """
    # First parse
    async with httpx.AsyncClient(timeout=120) as client:
        parse_resp = await client.post(
            f"{CWM_SERVER}/v1/vision/parse",
            json={"image_base64": image_base64}
        )
        parsed = parse_resp.json()

        # Then ask CWM
        prompt = f"""UI elements on screen:
{parsed.get('elements_text', '')}

Question: {question}

Provide a clear answer based on the detected UI elements."""

        chat_resp = await client.post(
            f"{CWM_SERVER}/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 500
            }
        )
        return chat_resp.json()["choices"][0]["message"]["content"]


# --- Resources ---

@mcp.resource("vision://health")
async def health() -> str:
    """Check CWM Vision server health"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{CWM_SERVER}/health")
            return f"CWM Server: OK - {resp.json()}"
    except Exception as e:
        return f"CWM Server: ERROR - {e}"


if __name__ == "__main__":
    mcp.run()
