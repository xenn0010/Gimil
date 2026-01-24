"""
CWM Vision Server - Runs on MI300X GPU
Exposes /v1/vision/* endpoints for UI understanding

Deploy: python -m src.vision.server
"""

import base64
import re
from io import BytesIO
from typing import Optional, List

import numpy as np
from PIL import Image
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx

app = FastAPI(title="CWM Vision API", version="1.0.0")

# Lazy-loaded models
_detector = None
_ocr = None

CWM_URL = "http://localhost:8000/v1/chat/completions"


def get_detector():
    global _detector
    if _detector is None:
        from huggingface_hub import hf_hub_download
        from ultralytics import YOLO
        path = hf_hub_download("microsoft/OmniParser-v2.0", "icon_detect/model.pt")
        _detector = YOLO(path)
    return _detector


def get_ocr():
    global _ocr
    if _ocr is None:
        import easyocr
        _ocr = easyocr.Reader(['en'], gpu=False, verbose=False)
    return _ocr


# --- Models ---

class ParseRequest(BaseModel):
    image_base64: str
    confidence_threshold: float = 0.3


class Element(BaseModel):
    id: int
    label: Optional[str]
    type: str
    position: str
    bbox: List[int]
    center: List[int]
    confidence: float


class ParseResponse(BaseModel):
    resolution: List[int]
    elements: List[Element]
    elements_text: str


class ActRequest(BaseModel):
    image_base64: str
    task: str


class ActResponse(BaseModel):
    task: str
    element_id: Optional[int]
    label: Optional[str]
    coordinates: Optional[List[int]]
    reasoning: str


# --- Helpers ---

def decode_image(b64: str) -> Image.Image:
    return Image.open(BytesIO(base64.b64decode(b64))).convert("RGB")


def get_label(ocr_results, bbox):
    x1, y1, x2, y2 = bbox
    for pts, text, _ in ocr_results:
        cx = np.mean([p[0] for p in pts])
        cy = np.mean([p[1] for p in pts])
        if x1 <= cx <= x2 and y1 <= cy <= y2:
            return text
    return None


def parse(image: Image.Image, conf: float = 0.3) -> ParseResponse:
    w, h = image.size
    det = get_detector()(image, conf=conf, verbose=False, device="cpu")
    ocr_res = get_ocr().readtext(np.array(image))

    elements = []
    for r in det:
        for i, box in enumerate(r.boxes.cpu()):
            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

            label = get_label(ocr_res, [x1, y1, x2, y2])
            v = "top" if cy < h/3 else ("mid" if cy < 2*h/3 else "bot")
            hp = "left" if cx < w/3 else ("ctr" if cx < 2*w/3 else "right")
            etype = "header" if cy < h*0.1 else ("sidebar" if cx > w*0.85 else "button")

            elements.append(Element(
                id=i+1, label=label, type=etype,
                position=f"{v}-{hp}", bbox=[x1,y1,x2,y2],
                center=[cx,cy], confidence=round(box.conf[0].item(), 2)
            ))

    lines = [f"Screen {w}x{h}, {len(elements)} elements:"]
    for el in elements:
        lbl = f'"{el.label}"' if el.label else "(no label)"
        lines.append(f"[{el.id}] {lbl} {el.type} {el.position} ({el.center[0]},{el.center[1]})")

    return ParseResponse(resolution=[w,h], elements=elements, elements_text="\n".join(lines))


async def cwm_reason(elements_text: str, task: str) -> tuple[Optional[int], str]:
    prompt = f"""UI elements:
{elements_text}

Task: {task}

Pick the best element. Answer: CLICK [number]"""

    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(CWM_URL, json={
            "model": "facebook/cwm",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 400, "temperature": 0.0
        })
        text = r.json()["choices"][0]["message"]["content"]

    match = re.search(r"CLICK\s*\[?(\d+)\]?", text, re.I)
    return (int(match.group(1)) if match else None), text


# --- Endpoints ---

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/vision/parse", response_model=ParseResponse)
async def parse_endpoint(req: ParseRequest):
    try:
        return parse(decode_image(req.image_base64), req.confidence_threshold)
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/v1/vision/act", response_model=ActResponse)
async def act_endpoint(req: ActRequest):
    try:
        parsed = parse(decode_image(req.image_base64))
        elem_id, reasoning = await cwm_reason(parsed.elements_text, req.task)

        coords, label = None, None
        if elem_id:
            for el in parsed.elements:
                if el.id == elem_id:
                    coords, label = el.center, el.label
                    break

        return ActResponse(
            task=req.task, element_id=elem_id,
            label=label, coordinates=coords, reasoning=reasoning
        )
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/v1/vision/describe")
async def describe_endpoint(req: ParseRequest):
    parsed = parse(decode_image(req.image_base64))

    prompt = f"""UI: {parsed.elements_text}

Describe: 1) What app/page 2) Purpose 3) Available actions"""

    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(CWM_URL, json={
            "model": "facebook/cwm",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 300
        })

    return {"description": r.json()["choices"][0]["message"]["content"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
