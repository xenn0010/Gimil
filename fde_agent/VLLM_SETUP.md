# vLLM Server Setup for CWM on AMD MI300X

## Current Problem

Your vLLM server is configured with **max_model_len: 8192** but CWM supports **131,072 tokens**!

This is causing your autonomous agent to fail because:
- 47 tools = ~900 tokens
- System prompt = ~200 tokens
- User message = ~500 tokens
- Response space needed = 4096+ tokens
- **Total = ~5700 tokens minimum**

With only 8192 total, there's barely room for the response!

## Solution: Restart vLLM with Full Context

### Step 1: SSH to Your Server

```bash
ssh user@165.245.133.196
```

### Step 2: Stop Current vLLM Server

```bash
# Find the vLLM process
ps aux | grep vllm

# Kill it (replace PID with actual process ID)
kill <PID>

# Or force kill all vLLM processes
pkill -9 -f "vllm.entrypoints.openai.api_server"
```

### Step 3: Verify ROCm is Available

```bash
# Check ROCm installation
rocm-smi

# Should show your MI300X GPU(s)
# Verify version
cat /opt/rocm/.info/version
```

### Step 4: Start vLLM with Correct Configuration

```bash
# Set environment variables for ROCm
export ROCM_PATH=/opt/rocm
export HSA_OVERRIDE_GFX_VERSION=9.4.2

# Start vLLM server with FULL 131k context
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
  > vllm_server.log 2>&1 &

# Save the process ID
echo $! > vllm.pid
```

### Step 5: Verify Server Started

```bash
# Wait a few seconds for startup
sleep 10

# Check if running
tail -f vllm_server.log

# Test the server
curl http://localhost:8080/v1/models | jq '.data[0].max_model_len'
# Should output: 131072
```

## Configuration Explained

| Parameter | Value | Why |
|-----------|-------|-----|
| `--max-model-len` | 131072 | Full CWM context window! |
| `--tensor-parallel-size` | 4 | Use all 4 GPU dies on MI300X |
| `--gpu-memory-utilization` | 0.90 | Use 90% of 192GB HBM |
| `--enable-prefix-caching` | - | Cache tool descriptions (huge speedup!) |
| `--max-num-seqs` | 8 | Batch up to 8 requests |
| `--dtype` | auto | Let vLLM choose optimal precision |

## Expected Behavior After Restart

### Before (8192 limit):
```
Agent → 47 tools + prompt = ~5000 tokens
Response space = 8192 - 5000 = 3192 tokens ❌
Result: 400 Bad Request
```

### After (131k limit):
```
Agent → 47 tools + prompt = ~5000 tokens
Response space = 131072 - 5000 = 126k tokens ✅
Result: Fast, successful inference!
```

## Performance Expectations

With this setup on MI300X:

- **Inference speed**: ~15-20 tokens/sec (dense 70B model)
- **First token latency**: ~1-2 seconds
- **Context handling**: Can process entire codebases
- **Batch throughput**: 8 concurrent requests

## Troubleshooting

### If server won't start:

**Out of memory:**
```bash
# Reduce GPU utilization
--gpu-memory-utilization 0.80
```

**Can't find model:**
```bash
# Check model path
ls ~/.cache/huggingface/hub/models--facebook--cwm

# Or download explicitly
huggingface-cli download facebook/cwm
```

**ROCm issues:**
```bash
# Verify ROCm sees GPUs
rocm-smi

# Check driver
dmesg | grep amdgpu
```

### If server starts but fails requests:

**Check logs:**
```bash
tail -100 vllm_server.log
```

**Test basic inference:**
```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "facebook/cwm",
    "messages": [{"role": "user", "content": "Say hi"}],
    "max_tokens": 10
  }'
```

## Monitoring

**Check GPU usage:**
```bash
watch -n 1 rocm-smi
```

**Check server logs:**
```bash
tail -f vllm_server.log
```

**Check requests:**
```bash
# Remove --disable-log-requests to see all requests
grep "POST /v1/chat" vllm_server.log
```

## Auto-Restart on Boot (Optional)

Create systemd service:

```bash
sudo nano /etc/systemd/system/vllm-cwm.service
```

```ini
[Unit]
Description=vLLM Server for CWM
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username
Environment="ROCM_PATH=/opt/rocm"
Environment="HSA_OVERRIDE_GFX_VERSION=9.4.2"
ExecStart=/usr/bin/python3 -m vllm.entrypoints.openai.api_server \
  --model facebook/cwm \
  --host 0.0.0.0 \
  --port 8080 \
  --max-model-len 131072 \
  --gpu-memory-utilization 0.90 \
  --tensor-parallel-size 4 \
  --enable-prefix-caching \
  --trust-remote-code \
  --dtype auto \
  --max-num-seqs 8
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable it:
```bash
sudo systemctl enable vllm-cwm
sudo systemctl start vllm-cwm
sudo systemctl status vllm-cwm
```

## Verification Checklist

After restart, verify:

- [ ] Server responds: `curl http://localhost:8080/v1/models`
- [ ] Context is 131k: Check `max_model_len` in response
- [ ] GPUs are utilized: `rocm-smi` shows activity
- [ ] Agent works: Run `python3 demo_self_healing.py`

## Expected Output

When you run the agent after fixing the server, you should see:

```
🤖 Agent starting debugging loop...

🔧 Tool Call: run_in_sandbox({"command":"cd /tmp/failing_project && pytest"})
📋 Tool Result: FAILED test_calculate_discount...

🔧 Tool Call: read_file({"file_path":"/tmp/failing_project/shopping.py"})
📋 Tool Result: def calculate_discount(price, discount_percent)...

💭 Agent: I see the bug - should divide by 100...

🔧 Tool Call: write_file({"file_path":"...", "content":"..."})
📋 Tool Result: Wrote 234 chars...

🔧 Tool Call: run_in_sandbox({"command":"cd /tmp/failing_project && pytest"})
📋 Tool Result: ===== 3 passed in 1.23s =====

✅ ALL TESTS PASSED!
```

## Next Steps After Server Restart

1. Test basic inference: `curl http://localhost:8080/v1/models`
2. Verify 131k context: Check `max_model_len` in response
3. Run agent demo: `python3 demo_self_healing.py`
4. Enjoy autonomous debugging! 🚀

---

**Remember:** The vLLM server needs to be running on **165.245.133.196** (your remote GPU server), not your local machine!
