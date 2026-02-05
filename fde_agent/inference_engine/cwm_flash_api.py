"""
CWM High-Performance API with Flash Attention + torch.compile
Optimized for AMD MI300X with ROCm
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

app = FastAPI(title="CWM Flash API")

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
    """Load model with Flash Attention and compile optimizations"""
    global model, tokenizer

    print(f"Loading {MODEL_ID} with Flash Attention...")

    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)

    # Load config and enable Flash Attention
    config = AutoConfig.from_pretrained(MODEL_ID, trust_remote_code=True)

    # Enable Flash Attention 2 if supported
    try:
        config._attn_implementation = "flash_attention_2"
        print("Flash Attention 2 enabled in config")
    except Exception as e:
        print(f"Could not set flash attention in config: {e}")

    # Load model with optimizations
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        config=config,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
        attn_implementation="flash_attention_2",  # Force Flash Attention
    )

    # Apply torch.compile for additional speedup (2-3x on decode)
    print("Applying torch.compile...")
    try:
        model = torch.compile(model, mode="reduce-overhead", fullgraph=False)
        print("torch.compile applied successfully")
    except Exception as e:
        print(f"torch.compile failed (will continue without): {e}")

    model.eval()

    # Warm up with a small generation
    print("Warming up model...")
    warmup_input = tokenizer("Hello", return_tensors="pt").to(model.device)
    with torch.no_grad():
        _ = model.generate(**warmup_input, max_new_tokens=5)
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

    # Generate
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

    # Clean up
    for stop in ["<|end|>", "<|end_of_turn|>", "<|eot_id|>"]:
        if stop in response:
            response = response.split(stop)[0]

    completion_tokens = outputs.shape[1] - prompt_tokens

    print(f"Generated {completion_tokens} tokens in {gen_time:.2f}s ({completion_tokens/gen_time:.1f} tok/s)")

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
