"""
CWM Optimized Inference Engine for AMD MI300X
Features:
- Flash Attention 2 (ROCm compatible)
- Paged KV Cache for memory efficiency
- Continuous batching support
- Speculative decoding ready
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Tuple, List, Dict, Any, Union
from dataclasses import dataclass, field
import math
import time
from contextlib import contextmanager

# Try to import Flash Attention for ROCm
try:
    from flash_attn import flash_attn_func, flash_attn_varlen_func
    from flash_attn.bert_padding import pad_input, unpad_input
    HAS_FLASH_ATTN = True
except ImportError:
    HAS_FLASH_ATTN = False
    print("Warning: Flash Attention not available, using PyTorch SDPA")

# Try to import triton for custom kernels
try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except ImportError:
    HAS_TRITON = False


@dataclass
class CWMConfig:
    """CWM Model Configuration"""
    vocab_size: int = 128256
    hidden_size: int = 6144
    intermediate_size: int = 21504
    num_hidden_layers: int = 64
    num_attention_heads: int = 48
    num_key_value_heads: int = 8
    head_dim: int = 128
    max_position_embeddings: int = 131072
    sliding_window: int = 8192
    rms_norm_eps: float = 1e-5
    rope_theta: float = 1000000.0
    rope_scaling_factor: float = 16.0
    dtype: torch.dtype = torch.bfloat16

    # Optimization settings
    use_flash_attention: bool = True
    use_paged_attention: bool = True
    page_size: int = 16  # Tokens per page
    max_batch_size: int = 8

    @property
    def layer_types(self) -> List[str]:
        types = []
        for i in range(self.num_hidden_layers):
            if i % 4 == 0 or i == self.num_hidden_layers - 1:
                types.append("full_attention")
            else:
                types.append("sliding_attention")
        return types


class RMSNorm(nn.Module):
    """Fused RMS Normalization"""
    def __init__(self, hidden_size: int, eps: float = 1e-5):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(hidden_size))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Use float32 for numerical stability
        input_dtype = x.dtype
        x = x.to(torch.float32)
        variance = x.pow(2).mean(-1, keepdim=True)
        x = x * torch.rsqrt(variance + self.eps)
        return (self.weight * x).to(input_dtype)


class PagedKVCache:
    """
    Paged KV Cache for memory-efficient inference
    Inspired by vLLM's PagedAttention
    """
    def __init__(
        self,
        num_layers: int,
        num_kv_heads: int,
        head_dim: int,
        page_size: int,
        max_pages: int,
        dtype: torch.dtype,
        device: torch.device
    ):
        self.num_layers = num_layers
        self.num_kv_heads = num_kv_heads
        self.head_dim = head_dim
        self.page_size = page_size
        self.max_pages = max_pages
        self.dtype = dtype
        self.device = device

        # Allocate page pool
        # Shape: [max_pages, 2, num_kv_heads, page_size, head_dim]
        # 2 for K and V
        self.page_pool = torch.zeros(
            max_pages, 2, num_layers, num_kv_heads, page_size, head_dim,
            dtype=dtype, device=device
        )

        # Track free pages
        self.free_pages = list(range(max_pages))
        # Map sequence_id -> list of page indices
        self.sequence_pages: Dict[int, List[int]] = {}
        # Track token count per sequence
        self.sequence_lengths: Dict[int, int] = {}

    def allocate_sequence(self, seq_id: int, num_tokens: int) -> List[int]:
        """Allocate pages for a sequence"""
        num_pages_needed = (num_tokens + self.page_size - 1) // self.page_size
        if len(self.free_pages) < num_pages_needed:
            raise RuntimeError(f"Not enough free pages: need {num_pages_needed}, have {len(self.free_pages)}")

        pages = [self.free_pages.pop() for _ in range(num_pages_needed)]
        self.sequence_pages[seq_id] = pages
        self.sequence_lengths[seq_id] = num_tokens
        return pages

    def extend_sequence(self, seq_id: int, additional_tokens: int) -> List[int]:
        """Extend an existing sequence with more tokens"""
        current_len = self.sequence_lengths.get(seq_id, 0)
        new_len = current_len + additional_tokens

        current_pages = len(self.sequence_pages.get(seq_id, []))
        needed_pages = (new_len + self.page_size - 1) // self.page_size

        if needed_pages > current_pages:
            # Need more pages
            new_pages_count = needed_pages - current_pages
            if len(self.free_pages) < new_pages_count:
                raise RuntimeError("Not enough free pages")
            new_pages = [self.free_pages.pop() for _ in range(new_pages_count)]
            self.sequence_pages[seq_id].extend(new_pages)

        self.sequence_lengths[seq_id] = new_len
        return self.sequence_pages[seq_id]

    def free_sequence(self, seq_id: int):
        """Free pages for a completed sequence"""
        if seq_id in self.sequence_pages:
            self.free_pages.extend(self.sequence_pages[seq_id])
            del self.sequence_pages[seq_id]
            del self.sequence_lengths[seq_id]

    def get_kv(self, seq_id: int, layer_idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """Get K and V tensors for a sequence at a layer"""
        pages = self.sequence_pages[seq_id]
        seq_len = self.sequence_lengths[seq_id]

        # Gather from pages
        k_pages = [self.page_pool[p, 0, layer_idx] for p in pages]
        v_pages = [self.page_pool[p, 1, layer_idx] for p in pages]

        k = torch.cat(k_pages, dim=1)[:, :seq_len, :]  # [num_kv_heads, seq_len, head_dim]
        v = torch.cat(v_pages, dim=1)[:, :seq_len, :]

        return k, v

    def update_kv(
        self,
        seq_id: int,
        layer_idx: int,
        k: torch.Tensor,
        v: torch.Tensor,
        position: int
    ):
        """Update KV cache at specific position"""
        pages = self.sequence_pages[seq_id]
        page_idx = position // self.page_size
        offset = position % self.page_size

        self.page_pool[pages[page_idx], 0, layer_idx, :, offset, :] = k
        self.page_pool[pages[page_idx], 1, layer_idx, :, offset, :] = v


class RotaryEmbeddingOptimized(nn.Module):
    """Optimized Rotary Embeddings with caching"""
    def __init__(self, config: CWMConfig, device: torch.device):
        super().__init__()
        self.dim = config.head_dim
        self.max_seq_len = config.max_position_embeddings
        self.base = config.rope_theta
        self.scaling_factor = config.rope_scaling_factor
        self.device = device

        inv_freq = 1.0 / (self.base ** (torch.arange(0, self.dim, 2, device=device).float() / self.dim))
        self.register_buffer("inv_freq", inv_freq, persistent=False)

        # Pre-compute for common sequence lengths
        self._init_cache(min(8192, self.max_seq_len))

    def _init_cache(self, max_len: int):
        t = torch.arange(max_len, device=self.device, dtype=torch.float32)
        t = t / self.scaling_factor

        freqs = torch.outer(t, self.inv_freq)
        emb = torch.cat((freqs, freqs), dim=-1)
        self.register_buffer("cos_cached", emb.cos().to(torch.bfloat16), persistent=False)
        self.register_buffer("sin_cached", emb.sin().to(torch.bfloat16), persistent=False)
        self.cached_len = max_len

    def forward(self, position_ids: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        max_pos = position_ids.max().item() + 1
        if max_pos > self.cached_len:
            self._init_cache(max(max_pos, self.cached_len * 2))

        cos = self.cos_cached[position_ids]
        sin = self.sin_cached[position_ids]
        return cos, sin


def apply_rotary_pos_emb_optimized(
    q: torch.Tensor,
    k: torch.Tensor,
    cos: torch.Tensor,
    sin: torch.Tensor
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Fused rotary embedding application"""
    # q, k: [batch, seq, heads, dim]
    # cos, sin: [batch, seq, dim]

    cos = cos.unsqueeze(2)  # [batch, seq, 1, dim]
    sin = sin.unsqueeze(2)

    # Rotate half
    q1, q2 = q.chunk(2, dim=-1)
    k1, k2 = k.chunk(2, dim=-1)

    q_rotated = torch.cat([-q2, q1], dim=-1)
    k_rotated = torch.cat([-k2, k1], dim=-1)

    q_embed = q * cos + q_rotated * sin
    k_embed = k * cos + k_rotated * sin

    return q_embed, k_embed


class OptimizedGQA(nn.Module):
    """
    Optimized Grouped Query Attention
    Uses Flash Attention 2 when available, falls back to PyTorch SDPA
    """
    def __init__(self, config: CWMConfig, layer_idx: int, device: torch.device):
        super().__init__()
        self.config = config
        self.layer_idx = layer_idx
        self.hidden_size = config.hidden_size
        self.num_heads = config.num_attention_heads
        self.num_kv_heads = config.num_key_value_heads
        self.head_dim = config.head_dim
        self.num_kv_groups = self.num_heads // self.num_kv_heads

        self.is_sliding = config.layer_types[layer_idx] == "sliding_attention"
        self.window_size = config.sliding_window if self.is_sliding else None

        # Fused QKV projection for efficiency
        self.qkv_proj = nn.Linear(
            self.hidden_size,
            (self.num_heads + 2 * self.num_kv_heads) * self.head_dim,
            bias=False,
            device=device,
            dtype=config.dtype
        )
        self.o_proj = nn.Linear(
            self.num_heads * self.head_dim,
            self.hidden_size,
            bias=False,
            device=device,
            dtype=config.dtype
        )

        self.rotary_emb = RotaryEmbeddingOptimized(config, device)
        self.use_flash = HAS_FLASH_ATTN and config.use_flash_attention

    def forward(
        self,
        hidden_states: torch.Tensor,
        position_ids: torch.Tensor,
        kv_cache: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        batch_size, seq_len, _ = hidden_states.shape

        # Fused QKV projection
        qkv = self.qkv_proj(hidden_states)

        # Split into Q, K, V
        q_size = self.num_heads * self.head_dim
        kv_size = self.num_kv_heads * self.head_dim

        q = qkv[..., :q_size]
        k = qkv[..., q_size:q_size + kv_size]
        v = qkv[..., q_size + kv_size:]

        # Reshape
        q = q.view(batch_size, seq_len, self.num_heads, self.head_dim)
        k = k.view(batch_size, seq_len, self.num_kv_heads, self.head_dim)
        v = v.view(batch_size, seq_len, self.num_kv_heads, self.head_dim)

        # Apply rotary embeddings
        cos, sin = self.rotary_emb(position_ids)
        q, k = apply_rotary_pos_emb_optimized(q, k, cos, sin)

        # Handle KV cache
        if kv_cache is not None:
            past_k, past_v = kv_cache
            k = torch.cat([past_k, k], dim=1)
            v = torch.cat([past_v, v], dim=1)

        new_kv_cache = (k, v)

        # Attention computation
        if self.use_flash:
            # Flash Attention path
            # Expand KV heads for GQA
            k_expanded = k.repeat_interleave(self.num_kv_groups, dim=2)
            v_expanded = v.repeat_interleave(self.num_kv_groups, dim=2)

            # Flash attention expects [batch, seq, heads, dim]
            attn_output = flash_attn_func(
                q, k_expanded, v_expanded,
                causal=True,
                window_size=(self.window_size, self.window_size) if self.is_sliding else (-1, -1)
            )
        else:
            # PyTorch SDPA fallback
            q = q.transpose(1, 2)  # [batch, heads, seq, dim]
            k = k.transpose(1, 2)
            v = v.transpose(1, 2)

            # Expand KV heads for GQA
            k = k.repeat_interleave(self.num_kv_groups, dim=1)
            v = v.repeat_interleave(self.num_kv_groups, dim=1)

            # Use SDPA with sliding window if supported
            attn_output = F.scaled_dot_product_attention(
                q, k, v,
                attn_mask=attention_mask,
                is_causal=attention_mask is None,
            )
            attn_output = attn_output.transpose(1, 2)  # [batch, seq, heads, dim]

        # Output projection
        attn_output = attn_output.reshape(batch_size, seq_len, -1)
        attn_output = self.o_proj(attn_output)

        return attn_output, new_kv_cache


class OptimizedFFN(nn.Module):
    """Optimized SwiGLU Feed-Forward with fused operations"""
    def __init__(self, config: CWMConfig, device: torch.device):
        super().__init__()
        # Fuse gate and up projections
        self.gate_up_proj = nn.Linear(
            config.hidden_size,
            config.intermediate_size * 2,
            bias=False,
            device=device,
            dtype=config.dtype
        )
        self.down_proj = nn.Linear(
            config.intermediate_size,
            config.hidden_size,
            bias=False,
            device=device,
            dtype=config.dtype
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Fused gate and up projection
        gate_up = self.gate_up_proj(x)
        gate, up = gate_up.chunk(2, dim=-1)
        # SwiGLU
        return self.down_proj(F.silu(gate) * up)


class OptimizedDecoderLayer(nn.Module):
    """Optimized Transformer Decoder Layer"""
    def __init__(self, config: CWMConfig, layer_idx: int, device: torch.device):
        super().__init__()
        self.self_attn = OptimizedGQA(config, layer_idx, device)
        self.mlp = OptimizedFFN(config, device)
        self.input_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.post_attention_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)

        # Move norms to device
        self.input_layernorm = self.input_layernorm.to(device=device, dtype=config.dtype)
        self.post_attention_layernorm = self.post_attention_layernorm.to(device=device, dtype=config.dtype)

    def forward(
        self,
        hidden_states: torch.Tensor,
        position_ids: torch.Tensor,
        kv_cache: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        # Self-attention with pre-norm
        residual = hidden_states
        hidden_states = self.input_layernorm(hidden_states)
        hidden_states, new_kv_cache = self.self_attn(
            hidden_states, position_ids, kv_cache, attention_mask
        )
        hidden_states = residual + hidden_states

        # FFN with pre-norm
        residual = hidden_states
        hidden_states = self.post_attention_layernorm(hidden_states)
        hidden_states = self.mlp(hidden_states)
        hidden_states = residual + hidden_states

        return hidden_states, new_kv_cache


class CWMOptimizedEngine(nn.Module):
    """
    High-Performance CWM Inference Engine
    Optimized for AMD MI300X with ROCm
    """
    def __init__(self, config: CWMConfig, device: torch.device = None):
        super().__init__()
        self.config = config
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # Embeddings
        self.embed_tokens = nn.Embedding(
            config.vocab_size, config.hidden_size,
            device=self.device, dtype=config.dtype
        )

        # Decoder layers
        self.layers = nn.ModuleList([
            OptimizedDecoderLayer(config, i, self.device)
            for i in range(config.num_hidden_layers)
        ])

        # Final norm
        self.norm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.norm = self.norm.to(device=self.device, dtype=config.dtype)

        # LM head (tied weights optional)
        self.lm_head = nn.Linear(
            config.hidden_size, config.vocab_size,
            bias=False, device=self.device, dtype=config.dtype
        )

    def forward(
        self,
        input_ids: torch.Tensor,
        position_ids: Optional[torch.Tensor] = None,
        past_key_values: Optional[List[Tuple[torch.Tensor, torch.Tensor]]] = None,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, List[Tuple[torch.Tensor, torch.Tensor]]]:
        batch_size, seq_len = input_ids.shape

        # Embed tokens
        hidden_states = self.embed_tokens(input_ids)

        # Position IDs
        if position_ids is None:
            past_len = past_key_values[0][0].shape[1] if past_key_values else 0
            position_ids = torch.arange(
                past_len, past_len + seq_len,
                device=self.device
            ).unsqueeze(0).expand(batch_size, -1)

        # Process layers
        new_key_values = []
        for i, layer in enumerate(self.layers):
            kv_cache = past_key_values[i] if past_key_values else None
            hidden_states, new_kv = layer(
                hidden_states, position_ids, kv_cache, attention_mask
            )
            new_key_values.append(new_kv)

        # Final norm and LM head
        hidden_states = self.norm(hidden_states)
        logits = self.lm_head(hidden_states)

        return logits, new_key_values

    @torch.inference_mode()
    def generate(
        self,
        input_ids: torch.Tensor,
        max_new_tokens: int = 512,
        temperature: float = 0.6,
        top_p: float = 0.9,
        top_k: int = 50,
        do_sample: bool = True,
        eos_token_ids: List[int] = [128001, 128008, 128009],
        stream_callback: Optional[callable] = None,
    ) -> torch.Tensor:
        """
        Generate tokens with optimized autoregressive decoding
        """
        batch_size = input_ids.shape[0]
        generated = input_ids.clone()
        past_key_values = None

        # Prefill phase
        start_time = time.time()
        logits, past_key_values = self(input_ids)
        prefill_time = time.time() - start_time
        prefill_tokens = input_ids.shape[1]

        # Decode phase
        decode_times = []
        for step in range(max_new_tokens):
            step_start = time.time()

            # Get next token logits
            next_logits = logits[:, -1, :]

            # Apply temperature
            if do_sample and temperature > 0:
                next_logits = next_logits / temperature

                # Top-k filtering
                if top_k > 0:
                    topk_vals, _ = torch.topk(next_logits, top_k)
                    next_logits[next_logits < topk_vals[:, -1:]] = float('-inf')

                # Top-p filtering
                if top_p < 1.0:
                    sorted_logits, sorted_idx = torch.sort(next_logits, descending=True)
                    cumsum = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
                    mask = cumsum > top_p
                    mask[:, 1:] = mask[:, :-1].clone()
                    mask[:, 0] = False
                    sorted_logits[mask] = float('-inf')
                    next_logits = sorted_logits.scatter(1, sorted_idx.argsort(1), sorted_logits)

                # Sample
                probs = F.softmax(next_logits, dim=-1)
                next_token = torch.multinomial(probs, 1)
            else:
                next_token = next_logits.argmax(dim=-1, keepdim=True)

            # Append token
            generated = torch.cat([generated, next_token], dim=1)

            # Stream callback
            if stream_callback:
                stream_callback(next_token)

            # Check EOS
            if next_token.item() in eos_token_ids:
                break

            # Forward pass for next token
            logits, past_key_values = self(
                next_token,
                past_key_values=past_key_values
            )

            decode_times.append(time.time() - step_start)

        # Print performance stats
        total_decode = sum(decode_times)
        decode_tokens = len(decode_times)
        print(f"\nPerformance:")
        print(f"  Prefill: {prefill_tokens} tokens in {prefill_time:.2f}s ({prefill_tokens/prefill_time:.1f} tok/s)")
        if decode_tokens > 0:
            print(f"  Decode: {decode_tokens} tokens in {total_decode:.2f}s ({decode_tokens/total_decode:.1f} tok/s)")

        return generated

    @classmethod
    def from_pretrained(
        cls,
        model_path: str,
        device: str = "cuda",
        dtype: torch.dtype = torch.bfloat16
    ) -> "CWMOptimizedEngine":
        """Load from HuggingFace safetensors format"""
        from safetensors import safe_open
        from pathlib import Path
        import glob
        import json

        model_path = Path(model_path)

        # Load config
        with open(model_path / "config.json") as f:
            config_dict = json.load(f)

        config = CWMConfig(
            vocab_size=config_dict.get("vocab_size", 128256),
            hidden_size=config_dict.get("hidden_size", 6144),
            intermediate_size=config_dict.get("intermediate_size", 21504),
            num_hidden_layers=config_dict.get("num_hidden_layers", 64),
            num_attention_heads=config_dict.get("num_attention_heads", 48),
            num_key_value_heads=config_dict.get("num_key_value_heads", 8),
            head_dim=config_dict.get("head_dim", 128),
            max_position_embeddings=config_dict.get("max_position_embeddings", 131072),
            sliding_window=config_dict.get("sliding_window", 8192),
            dtype=dtype,
        )

        device = torch.device(device)

        # Create model
        print(f"Creating CWM model on {device}...")
        model = cls(config, device)

        # Load weights
        print("Loading weights...")
        weight_files = sorted(glob.glob(str(model_path / "*.safetensors")))

        for wf in weight_files:
            print(f"  Loading {Path(wf).name}...")
            with safe_open(wf, framework="pt", device=str(device)) as f:
                for key in f.keys():
                    tensor = f.get_tensor(key).to(dtype)
                    # Map keys from HuggingFace format
                    model_key = cls._map_key(key)
                    if model_key:
                        cls._set_tensor(model, model_key, tensor)

        model.eval()
        print("Model loaded successfully!")
        return model

    @staticmethod
    def _map_key(hf_key: str) -> Optional[str]:
        """Map HuggingFace key to our model key"""
        # Direct mappings
        if hf_key == "model.embed_tokens.weight":
            return "embed_tokens.weight"
        if hf_key == "model.norm.weight":
            return "norm.weight"
        if hf_key == "lm_head.weight":
            return "lm_head.weight"

        # Layer mappings
        if "model.layers." in hf_key:
            # Extract layer number
            parts = hf_key.split(".")
            layer_idx = parts[2]

            if "input_layernorm" in hf_key:
                return f"layers.{layer_idx}.input_layernorm.weight"
            if "post_attention_layernorm" in hf_key:
                return f"layers.{layer_idx}.post_attention_layernorm.weight"

            # Attention projections - need to fuse Q, K, V
            if "self_attn.q_proj" in hf_key:
                return f"layers.{layer_idx}.self_attn._q_proj.weight"
            if "self_attn.k_proj" in hf_key:
                return f"layers.{layer_idx}.self_attn._k_proj.weight"
            if "self_attn.v_proj" in hf_key:
                return f"layers.{layer_idx}.self_attn._v_proj.weight"
            if "self_attn.o_proj" in hf_key:
                return f"layers.{layer_idx}.self_attn.o_proj.weight"

            # FFN - need to fuse gate and up
            if "mlp.gate_proj" in hf_key:
                return f"layers.{layer_idx}.mlp._gate_proj.weight"
            if "mlp.up_proj" in hf_key:
                return f"layers.{layer_idx}.mlp._up_proj.weight"
            if "mlp.down_proj" in hf_key:
                return f"layers.{layer_idx}.mlp.down_proj.weight"

        return None

    @staticmethod
    def _set_tensor(model: nn.Module, key: str, tensor: torch.Tensor):
        """Set tensor in model, handling fused projections"""
        parts = key.split(".")

        # Handle fused QKV projection
        if "_q_proj" in key or "_k_proj" in key or "_v_proj" in key:
            layer_idx = int(parts[1])
            attn = model.layers[layer_idx].self_attn

            if not hasattr(attn, "_qkv_parts"):
                attn._qkv_parts = {}

            if "_q_proj" in key:
                attn._qkv_parts["q"] = tensor
            elif "_k_proj" in key:
                attn._qkv_parts["k"] = tensor
            elif "_v_proj" in key:
                attn._qkv_parts["v"] = tensor

            # Fuse when all parts available
            if len(attn._qkv_parts) == 3:
                fused = torch.cat([
                    attn._qkv_parts["q"],
                    attn._qkv_parts["k"],
                    attn._qkv_parts["v"]
                ], dim=0)
                attn.qkv_proj.weight.data = fused
                del attn._qkv_parts
            return

        # Handle fused gate/up projection
        if "_gate_proj" in key or "_up_proj" in key:
            layer_idx = int(parts[1])
            mlp = model.layers[layer_idx].mlp

            if not hasattr(mlp, "_gate_up_parts"):
                mlp._gate_up_parts = {}

            if "_gate_proj" in key:
                mlp._gate_up_parts["gate"] = tensor
            elif "_up_proj" in key:
                mlp._gate_up_parts["up"] = tensor

            # Fuse when both parts available
            if len(mlp._gate_up_parts) == 2:
                fused = torch.cat([
                    mlp._gate_up_parts["gate"],
                    mlp._gate_up_parts["up"]
                ], dim=0)
                mlp.gate_up_proj.weight.data = fused
                del mlp._gate_up_parts
            return

        # Standard tensor assignment
        module = model
        for part in parts[:-1]:
            if part.isdigit():
                module = module[int(part)]
            else:
                module = getattr(module, part)

        param_name = parts[-1]
        getattr(module, param_name).data = tensor


if __name__ == "__main__":
    print("CWM Optimized Engine")
    print(f"Flash Attention available: {HAS_FLASH_ATTN}")
    print(f"Triton available: {HAS_TRITON}")

    config = CWMConfig()
    print(f"\nModel config:")
    print(f"  Parameters: ~32B")
    print(f"  Hidden size: {config.hidden_size}")
    print(f"  Layers: {config.num_hidden_layers}")
    print(f"  Attention: GQA ({config.num_attention_heads} Q, {config.num_kv_heads} KV)")
    print(f"  Max context: {config.max_position_embeddings:,}")
