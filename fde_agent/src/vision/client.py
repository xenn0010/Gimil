"""
CWM Vision Client
Connects to the CWM + OmniParser server for UI understanding and reasoning
"""

import base64
import httpx
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class UIElement(BaseModel):
    """Detected UI element"""
    id: int
    label: Optional[str]
    element_type: str
    position: str
    bbox: List[int]  # [x1, y1, x2, y2]
    center: List[int]  # [x, y]
    confidence: float


class ParseResult(BaseModel):
    """Result from parsing a screenshot"""
    resolution: List[int]
    elements: List[UIElement]
    elements_text: str


class ActionResult(BaseModel):
    """Result from reasoning about an action"""
    task: str
    element_id: Optional[int]
    label: Optional[str]
    coordinates: Optional[List[int]]
    reasoning: str
    confidence: float


class CWMVisionClient:
    """
    Client for CWM Vision API

    Provides:
    - Screenshot parsing (detect UI elements + OCR)
    - Action reasoning (which element to click for a task)
    - Workflow step extraction
    """

    def __init__(
        self,
        cwm_url: str = "http://165.245.133.196:8080",
        vision_url: Optional[str] = None,
        timeout: float = 120.0
    ):
        self.cwm_url = cwm_url.rstrip("/")
        self.vision_url = vision_url or f"{self.cwm_url}"
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)

    async def health_check(self) -> Dict[str, Any]:
        """Check if CWM server is healthy"""
        try:
            resp = await self._client.get(f"{self.cwm_url}/health")
            return {"status": "ok", "response": resp.json()}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def parse_screenshot(
        self,
        image: bytes | str,
        confidence_threshold: float = 0.3
    ) -> ParseResult:
        """
        Parse a screenshot to detect UI elements

        Args:
            image: Image bytes or base64 string
            confidence_threshold: Minimum confidence for element detection

        Returns:
            ParseResult with detected elements
        """
        if isinstance(image, bytes):
            image_b64 = base64.b64encode(image).decode()
        else:
            image_b64 = image

        resp = await self._client.post(
            f"{self.vision_url}/v1/vision/parse",
            json={
                "image_base64": image_b64,
                "confidence_threshold": confidence_threshold
            }
        )
        resp.raise_for_status()
        data = resp.json()

        elements = [
            UIElement(
                id=el["id"],
                label=el.get("label"),
                element_type=el.get("type", "button"),
                position=el["position"],
                bbox=el["bbox"],
                center=el["center"],
                confidence=el.get("confidence", 0.0)
            )
            for el in data["elements"]
        ]

        return ParseResult(
            resolution=data["resolution"],
            elements=elements,
            elements_text=data.get("elements_text", "")
        )

    async def reason_action(
        self,
        image: bytes | str,
        task: str
    ) -> ActionResult:
        """
        Determine which UI element to interact with for a task

        Args:
            image: Screenshot bytes or base64
            task: Natural language task description

        Returns:
            ActionResult with element to click and coordinates
        """
        if isinstance(image, bytes):
            image_b64 = base64.b64encode(image).decode()
        else:
            image_b64 = image

        resp = await self._client.post(
            f"{self.vision_url}/v1/vision/act",
            json={
                "image_base64": image_b64,
                "task": task
            }
        )
        resp.raise_for_status()
        data = resp.json()

        return ActionResult(
            task=data["task"],
            element_id=data.get("element_id"),
            label=data.get("label"),
            coordinates=data.get("coordinates"),
            reasoning=data.get("reasoning", ""),
            confidence=data.get("confidence", 0.0)
        )

    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.0
    ) -> str:
        """
        Direct chat with CWM model

        Args:
            messages: List of {"role": "user"|"assistant", "content": "..."}
            max_tokens: Maximum response tokens
            temperature: Sampling temperature

        Returns:
            Model response text
        """
        resp = await self._client.post(
            f"{self.cwm_url}/v1/chat/completions",
            json={
                "model": "facebook/cwm",
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    async def analyze_workflow(
        self,
        screenshots: List[bytes],
        description: str
    ) -> Dict[str, Any]:
        """
        Analyze a sequence of screenshots to extract workflow steps

        Args:
            screenshots: List of screenshot bytes in order
            description: High-level description of the workflow

        Returns:
            Extracted workflow with steps and actions
        """
        steps = []

        for i, screenshot in enumerate(screenshots):
            # Parse each screenshot
            parsed = await self.parse_screenshot(screenshot)

            # Ask CWM to describe what's happening
            prompt = f"""Screenshot {i+1} of {len(screenshots)} in workflow: "{description}"

UI Elements detected:
{parsed.elements_text}

What action is being performed or should be performed at this step?
Describe: 1) The current screen state 2) The likely action 3) The target element"""

            analysis = await self.chat([{"role": "user", "content": prompt}])

            steps.append({
                "step": i + 1,
                "elements": [el.model_dump() for el in parsed.elements],
                "analysis": analysis
            })

        return {
            "description": description,
            "total_steps": len(screenshots),
            "steps": steps
        }

    async def close(self):
        """Close the HTTP client"""
        await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
