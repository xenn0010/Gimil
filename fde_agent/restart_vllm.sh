#!/bin/bash

# Restart vLLM with proper configuration for CWM on AMD MI300X

echo "Stopping existing vLLM server..."
pkill -f "vllm.entrypoints.openai.api_server"
sleep 2

echo "Starting vLLM with optimized configuration..."

# Set ROCm environment
export ROCM_PATH=/opt/rocm
export HSA_OVERRIDE_GFX_VERSION=9.4.2

# Start vLLM server with proper settings
python -m vllm.entrypoints.openai.api_server \
  --model facebook/cwm \
  --host 0.0.0.0 \
  --port 8080 \
  --max-model-len 131072 \
  --gpu-memory-utilization 0.90 \
  --tensor-parallel-size 4 \
  --enable-prefix-caching \
  --trust-remote-code \
  --dtype auto \
  --max-num-seqs 8 \
  --disable-log-requests \
  2>&1 | tee vllm_server.log &

echo "vLLM server starting on port 8080..."
echo "Check vllm_server.log for details"
echo ""
echo "Test with:"
echo "  curl http://localhost:8080/v1/models"
