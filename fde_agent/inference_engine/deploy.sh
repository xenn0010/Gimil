#!/bin/bash
# CWM Inference Engine Deployment Script for AMD MI300X

set -e

echo "======================================"
echo "CWM Inference Engine Deployment"
echo "======================================"

# Check if we're running in Docker or directly
if [ -f /.dockerenv ]; then
    echo "Running inside Docker container"
    CONTAINER_MODE=1
else
    echo "Running on host system"
    CONTAINER_MODE=0
fi

# Set ROCm environment
export ROCM_PATH=/opt/rocm
export HSA_OVERRIDE_GFX_VERSION=9.4.2
export HIP_VISIBLE_DEVICES=0

# Check GPU availability
echo ""
echo "Checking GPU..."
if command -v rocm-smi &> /dev/null; then
    rocm-smi --showmeminfo vram | head -10
else
    echo "Warning: rocm-smi not found, GPU status unknown"
fi

# Install/upgrade dependencies
echo ""
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q torch --index-url https://download.pytorch.org/whl/rocm6.2 2>/dev/null || \
    pip install -q torch  # Fallback to default

pip install -q transformers safetensors fastapi uvicorn pydantic httpx

# Check for Flash Attention (optional)
echo ""
echo "Checking for Flash Attention..."
python3 -c "from flash_attn import flash_attn_func; print('Flash Attention: Available')" 2>/dev/null || \
    echo "Flash Attention: Not available (will use PyTorch SDPA)"

# Download model if not cached
echo ""
echo "Checking model cache..."
python3 << 'EOF'
from huggingface_hub import snapshot_download
import os

model_id = "facebook/cwm"
cache_dir = os.path.expanduser("~/.cache/huggingface/hub")

try:
    path = snapshot_download(model_id, local_files_only=True)
    print(f"Model cached at: {path}")
except:
    print("Model not in cache, downloading (this will take a while)...")
    path = snapshot_download(model_id)
    print(f"Model downloaded to: {path}")
EOF

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Start the server
echo ""
echo "======================================"
echo "Starting CWM API Server"
echo "======================================"
echo "Host: 0.0.0.0"
echo "Port: 8080"
echo ""

cd "$SCRIPT_DIR"
python3 api_server.py --host 0.0.0.0 --port 8080
