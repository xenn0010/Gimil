"""
CWM High-Performance API with SDPA + torch.compile
Optimized for AMD MI300X with ROCm
Uses PyTorch's native Scaled Dot Product Attention (faster than naive attention)
"""

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer, AutoConfig
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import time
import uuid
import os

# Disable Flash Attention to use SDPA
os.environ["TRANSFORMERS_NO_FLASH_ATTENTION"] = "1"

app = FastAPI(title="CWM SDPA API")

# Global model and tokenizer
model = None
tokenizer = None
MODEL_ID = "facebook/cwm"


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = MODEL_ID
    messages: List[Message]
    max_tokens: Optional[int] = 512
    temperature: Optional[float] = 0.6
    top_p: Optional[float] = 0.9
    stream: Optional[bool] = False


class ChatChoice(BaseModel):
    index: int
    message: Message
    finish_reason: str


class ChatUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatChoice]
    usage: ChatUsage


class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    max_model_len: int = 131072


class ModelList(BaseModel):
    object: str = "list"
    data: List[ModelInfo]


def load_model():
    """Load model with SDPA and compile optimizations"""
    global model, tokenizer

    print(f"Loading {MODEL_ID} with SDPA (Scaled Dot Product Attention)...")

    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)

    # Load model with SDPA (PyTorch's native efficient attention)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
        attn_implementation="sdpa",  # Use PyTorch's SDPA
    )

    print(f"Model loaded on {model.device}")
    print(f"Attention implementation: {model.config._attn_implementation}")

    # Apply torch.compile for additional speedup
    print("Applying torch.compile (mode=reduce-overhead)...")
    try:
        # Compile the model for faster inference
        model.forward = torch.compile(
            model.forward,
            mode="reduce-overhead",
            fullgraph=False
        )
        print("torch.compile applied to forward pass")
    except Exception as e:
        print(f"torch.compile failed (continuing without): {e}")

    model.eval()

    # Warm up with progressively larger inputs
    print("Warming up model (this helps torch.compile optimize)...")
    for length in [16, 64, 256]:
        warmup_text = "Hello " * (length // 2)
        warmup_input = tokenizer(warmup_text, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            _ = model.generate(**warmup_input, max_new_tokens=10, do_sample=False)
        print(f"  Warmed up with {warmup_input['input_ids'].shape[1]} tokens")

    print("Model ready!")
    return model, tokenizer


def format_chat(messages: List[Message]) -> str:
    """Format messages for CWM"""
    formatted = ""
    for msg in messages:
        if msg.role == "system":
            formatted += f"<|system|>\n{msg.content}<|end|>\n"
        elif msg.role == "user":
            formatted += f"<|user|>\n{msg.content}<|end|>\n"
        elif msg.role == "assistant":
            formatted += f"<|assistant|>\n{msg.content}<|end|>\n"
    formatted += "<|assistant|>\n"
    return formatted


@app.on_event("startup")
async def startup():
    load_model()


@app.get("/health")
async def health():
    return {"status": "healthy", "model": MODEL_ID}


@app.get("/v1/models")
def list_models():
    return ModelList(data=[ModelInfo(id=MODEL_ID)])


@app.post("/v1/chat/completions")
def chat_completion(request: ChatRequest):
    global model, tokenizer

    request_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"

    # Format input
    prompt = format_chat(request.messages)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    prompt_tokens = inputs["input_ids"].shape[1]

    # Generate with optimized settings
    start_time = time.time()

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=request.max_tokens,
            temperature=max(request.temperature, 0.01) if request.temperature else 0.6,
            top_p=request.top_p or 0.9,
            do_sample=(request.temperature or 0.6) > 0,
            pad_token_id=tokenizer.eos_token_id,
            use_cache=True,
        )

    gen_time = time.time() - start_time

    # Decode
    response = tokenizer.decode(outputs[0][prompt_tokens:], skip_special_tokens=True)

    # Clean up stop sequences
    for stop in ["<|end|>", "<|end_of_turn|>", "<|eot_id|>"]:
        if stop in response:
            response = response.split(stop)[0]

    completion_tokens = outputs.shape[1] - prompt_tokens
    tok_per_sec = completion_tokens / gen_time if gen_time > 0 else 0

    print(f"Generated {completion_tokens} tokens in {gen_time:.2f}s ({tok_per_sec:.1f} tok/s)")

    return ChatResponse(
        id=request_id,
        created=int(time.time()),
        model=request.model,
        choices=[
            ChatChoice(
                index=0,
                message=Message(role="assistant", content=response),
                finish_reason="stop"
            )
        ],
        usage=ChatUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens
        )
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
