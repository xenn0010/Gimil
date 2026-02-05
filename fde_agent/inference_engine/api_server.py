"""
CWM OpenAI-Compatible API Server
High-performance inference server for AMD MI300X with ROCm
"""

import torch
import asyncio
import uvicorn
import time
import uuid
import json
from typing import List, Optional, Dict, Any, AsyncGenerator
from dataclasses import dataclass
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
import logging

# Import our optimized engine
from cwm_optimized import CWMOptimizedEngine, CWMConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CWM-API")

# ============================================================================
# Request/Response Models (OpenAI Compatible)
# ============================================================================

class Message(BaseModel):
    role: str
    content: str
    name: Optional[str] = None

class ChatCompletionRequest(BaseModel):
    model: str = "facebook/cwm"
    messages: List[Message]
    temperature: Optional[float] = 0.6
    top_p: Optional[float] = 0.9
    top_k: Optional[int] = 50
    max_tokens: Optional[int] = 4096
    stream: Optional[bool] = False
    stop: Optional[List[str]] = None
    n: Optional[int] = 1

class ChatCompletionChoice(BaseModel):
    index: int
    message: Message
    finish_reason: str

class ChatCompletionUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: ChatCompletionUsage

class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "facebook"
    max_model_len: int = 131072

class ModelList(BaseModel):
    object: str = "list"
    data: List[ModelInfo]

# ============================================================================
# Engine Manager
# ============================================================================

class EngineManager:
    """Manages the CWM inference engine and tokenizer"""

    def __init__(self):
        self.engine: Optional[CWMOptimizedEngine] = None
        self.tokenizer = None
        self.device = None
        self.model_id = "facebook/cwm"

    async def initialize(self, model_path: str = None):
        """Initialize the engine and tokenizer"""
        logger.info("Initializing CWM Engine...")

        # Detect device
        if torch.cuda.is_available():
            self.device = torch.device("cuda")
            logger.info(f"Using GPU: {torch.cuda.get_device_name(0)}")
            logger.info(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
        else:
            self.device = torch.device("cpu")
            logger.info("Using CPU (GPU not available)")

        # Load tokenizer
        try:
            from transformers import AutoTokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_path or self.model_id,
                trust_remote_code=True
            )
            logger.info("Tokenizer loaded")
        except Exception as e:
            logger.error(f"Failed to load tokenizer: {e}")
            raise

        # Load model
        try:
            if model_path:
                self.engine = CWMOptimizedEngine.from_pretrained(
                    model_path,
                    device=str(self.device),
                    dtype=torch.bfloat16
                )
            else:
                # Try loading from HuggingFace cache or download
                from transformers import AutoModelForCausalLM
                logger.info("Loading model from HuggingFace (this may take a while)...")

                # For now, use transformers as fallback
                self.hf_model = AutoModelForCausalLM.from_pretrained(
                    self.model_id,
                    torch_dtype=torch.bfloat16,
                    device_map="auto",
                    trust_remote_code=True
                )
                self.engine = None  # Will use HF model instead
                logger.info("Model loaded via HuggingFace transformers")

            logger.info("Engine initialized successfully!")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def format_chat(self, messages: List[Message]) -> str:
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

    @torch.inference_mode()
    def generate(
        self,
        messages: List[Message],
        max_tokens: int = 4096,
        temperature: float = 0.6,
        top_p: float = 0.9,
        top_k: int = 50,
        stop_sequences: Optional[List[str]] = None
    ) -> tuple:
        """Generate completion"""
        # Format input
        prompt = self.format_chat(messages)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        prompt_tokens = inputs["input_ids"].shape[1]

        start_time = time.time()

        if self.engine:
            # Use optimized engine
            output_ids = self.engine.generate(
                inputs["input_ids"],
                max_new_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                do_sample=temperature > 0,
            )
        else:
            # Fallback to HuggingFace
            output_ids = self.hf_model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=max(temperature, 0.01),
                top_p=top_p,
                top_k=top_k,
                do_sample=temperature > 0,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        gen_time = time.time() - start_time

        # Decode response
        response = self.tokenizer.decode(
            output_ids[0][prompt_tokens:],
            skip_special_tokens=True
        )

        # Clean up response
        for stop in ["<|end|>", "<|end_of_turn|>", "<|eot_id|>"]:
            if stop in response:
                response = response.split(stop)[0]

        completion_tokens = output_ids.shape[1] - prompt_tokens

        logger.info(f"Generated {completion_tokens} tokens in {gen_time:.2f}s ({completion_tokens/gen_time:.1f} tok/s)")

        return response, prompt_tokens, completion_tokens

    async def generate_stream(
        self,
        messages: List[Message],
        max_tokens: int = 4096,
        temperature: float = 0.6,
        top_p: float = 0.9,
        top_k: int = 50,
    ) -> AsyncGenerator[str, None]:
        """Generate completion with streaming"""
        prompt = self.format_chat(messages)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

        # For streaming, we need to generate token by token
        generated_ids = inputs["input_ids"].clone()
        past_key_values = None

        eos_tokens = {128001, 128008, 128009}
        stop_strings = ["<|end|>", "<|end_of_turn|>"]
        generated_text = ""

        for _ in range(max_tokens):
            if self.engine:
                logits, past_key_values = self.engine(
                    generated_ids if past_key_values is None else generated_ids[:, -1:],
                    past_key_values=past_key_values
                )
            else:
                with torch.inference_mode():
                    outputs = self.hf_model(
                        input_ids=generated_ids if past_key_values is None else generated_ids[:, -1:],
                        past_key_values=past_key_values,
                        use_cache=True
                    )
                    logits = outputs.logits
                    past_key_values = outputs.past_key_values

            next_logits = logits[:, -1, :]

            # Sampling
            if temperature > 0:
                next_logits = next_logits / temperature
                probs = torch.softmax(next_logits, dim=-1)
                next_token = torch.multinomial(probs, 1)
            else:
                next_token = next_logits.argmax(dim=-1, keepdim=True)

            generated_ids = torch.cat([generated_ids, next_token], dim=-1)

            # Decode token
            token_text = self.tokenizer.decode(next_token[0], skip_special_tokens=True)
            generated_text += token_text

            # Check for stop conditions
            if next_token.item() in eos_tokens:
                break

            should_stop = False
            for stop in stop_strings:
                if stop in generated_text:
                    token_text = token_text.split(stop)[0]
                    should_stop = True
                    break

            if token_text:
                yield token_text

            if should_stop:
                break

            # Yield control back to event loop
            await asyncio.sleep(0)


# ============================================================================
# FastAPI Application
# ============================================================================

engine_manager = EngineManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize engine on startup"""
    import os
    model_path = os.environ.get("CWM_MODEL_PATH")
    await engine_manager.initialize(model_path)
    yield
    logger.info("Shutting down...")

app = FastAPI(
    title="CWM API Server",
    description="OpenAI-compatible API for Code World Model",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/v1/models")
async def list_models() -> ModelList:
    return ModelList(data=[
        ModelInfo(
            id="facebook/cwm",
            created=int(time.time()),
            max_model_len=131072
        )
    ])


@app.post("/v1/chat/completions")
async def chat_completion(request: ChatCompletionRequest):
    """OpenAI-compatible chat completion endpoint"""

    request_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"

    if request.stream:
        # Streaming response
        async def stream_generator():
            async for token in engine_manager.generate_stream(
                request.messages,
                max_tokens=request.max_tokens or 4096,
                temperature=request.temperature or 0.6,
                top_p=request.top_p or 0.9,
                top_k=request.top_k or 50,
            ):
                chunk = {
                    "id": request_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": request.model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": token},
                        "finish_reason": None
                    }]
                }
                yield f"data: {json.dumps(chunk)}\n\n"

            # Final chunk
            final_chunk = {
                "id": request_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": request.model,
                "choices": [{
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop"
                }]
            }
            yield f"data: {json.dumps(final_chunk)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(
            stream_generator(),
            media_type="text/event-stream"
        )

    else:
        # Non-streaming response
        try:
            response, prompt_tokens, completion_tokens = engine_manager.generate(
                request.messages,
                max_tokens=request.max_tokens or 4096,
                temperature=request.temperature or 0.6,
                top_p=request.top_p or 0.9,
                top_k=request.top_k or 50,
                stop_sequences=request.stop
            )

            return ChatCompletionResponse(
                id=request_id,
                created=int(time.time()),
                model=request.model,
                choices=[
                    ChatCompletionChoice(
                        index=0,
                        message=Message(role="assistant", content=response),
                        finish_reason="stop"
                    )
                ],
                usage=ChatCompletionUsage(
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens
                )
            )

        except Exception as e:
            logger.error(f"Generation error: {e}")
            raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CWM API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8080, help="Port to bind to")
    parser.add_argument("--model-path", default=None, help="Path to model weights")
    args = parser.parse_args()

    import os
    if args.model_path:
        os.environ["CWM_MODEL_PATH"] = args.model_path

    logger.info(f"Starting CWM API Server on {args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)
