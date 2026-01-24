import os
import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer
import uvicorn
import time

app = FastAPI()

# Model Configuration
MODEL_ID = "facebook/cwm"

print(f"Loading model {MODEL_ID} with optimizations...")
try:
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16, # Use bfloat16 as per config
        device_map="auto",
        trust_remote_code=True,
        attn_implementation="flash_attention_2" # Enforce Flash Attention 2
    )
    print("Model loaded. Compiling with torch.compile...")
    # Compile the model for faster inference
    # mode="reduce-overhead" is often good for inference
    model = torch.compile(model, mode="reduce-overhead", fullgraph=True)
    print("Model compiled.")
except Exception as e:
    print(f"Error loading/compiling model: {e}")
    model = None
    tokenizer = None

class GenerateRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 256
    temperature: float = 0.7

@app.post("/generate")
async def generate(request: GenerateRequest):
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
        
    inputs = tokenizer(request.prompt, return_tensors="pt").to(model.device)
    
    start_time = time.time()
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id
        )
    end_time = time.time()
    
    response_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    tokens_generated = len(outputs[0]) - len(inputs['input_ids'][0])
    
    return {
        "generated_text": response_text,
        "metrics": {
            "tokens_generated": tokens_generated,
            "time_sec": end_time - start_time,
            "tokens_per_sec": tokens_generated / (end_time - start_time) if end_time - start_time > 0 else 0
        }
    }

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
