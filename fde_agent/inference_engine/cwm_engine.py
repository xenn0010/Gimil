"""
CWM (Code World Model) High-Performance Inference Engine
Optimized for AMD MI300X with ROCm

Architecture:
- 32B parameters, 64 layers
- GQA: 48 query heads, 8 KV heads
- Alternating attention: 3 sliding (8k) + 1 full (131k)
- 131k context window
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass
import math
import json
from pathlib import Path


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

    # Layer types pattern (3 sliding + 1 full, repeated)
    @property
    def layer_types(self) -> List[str]:
        """Returns attention type for each layer"""
        types = []
        for i in range(self.num_hidden_layers):
            if i % 4 == 0 or i == self.num_hidden_layers - 1:
                types.append("full_attention")
            else:
                types.append("sliding_attention")
        return types

    @classmethod
    def from_json(cls, path: str) -> "CWMConfig":
        with open(path) as f:
            data = json.load(f)
        return cls(
            vocab_size=data.get("vocab_size", 128256),
            hidden_size=data.get("hidden_size", 6144),
            intermediate_size=data.get("intermediate_size", 21504),
            num_hidden_layers=data.get("num_hidden_layers", 64),
            num_attention_heads=data.get("num_attention_heads", 48),
            num_key_value_heads=data.get("num_key_value_heads", 8),
            head_dim=data.get("head_dim", 128),
            max_position_embeddings=data.get("max_position_embeddings", 131072),
            sliding_window=data.get("sliding_window", 8192),
            rms_norm_eps=data.get("rms_norm_eps", 1e-5),
            rope_theta=data.get("rope_theta", 1000000.0),
        )


class RMSNorm(nn.Module):
    """Root Mean Square Layer Normalization"""
    def __init__(self, hidden_size: int, eps: float = 1e-5):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(hidden_size))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        variance = x.pow(2).mean(-1, keepdim=True)
        x = x * torch.rsqrt(variance + self.eps)
        return self.weight * x


class RotaryEmbedding(nn.Module):
    """Rotary Position Embeddings with Llama3 scaling"""
    def __init__(self, config: CWMConfig):
        super().__init__()
        self.dim = config.head_dim
        self.max_seq_len = config.max_position_embeddings
        self.base = config.rope_theta
        self.scaling_factor = config.rope_scaling_factor

        # Compute inverse frequencies
        inv_freq = 1.0 / (self.base ** (torch.arange(0, self.dim, 2).float() / self.dim))
        self.register_buffer("inv_freq", inv_freq, persistent=False)

        # Precompute cos/sin cache
        self._build_cache(self.max_seq_len)

    def _build_cache(self, seq_len: int):
        t = torch.arange(seq_len, device=self.inv_freq.device, dtype=self.inv_freq.dtype)
        # Apply Llama3 scaling
        t = t / self.scaling_factor

        freqs = torch.outer(t, self.inv_freq)
        emb = torch.cat((freqs, freqs), dim=-1)
        self.register_buffer("cos_cached", emb.cos(), persistent=False)
        self.register_buffer("sin_cached", emb.sin(), persistent=False)

    def forward(self, x: torch.Tensor, position_ids: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        # x: [batch, seq_len, num_heads, head_dim]
        cos = self.cos_cached[position_ids]  # [batch, seq_len, head_dim]
        sin = self.sin_cached[position_ids]
        return cos.unsqueeze(2), sin.unsqueeze(2)


def rotate_half(x: torch.Tensor) -> torch.Tensor:
    """Rotate half the hidden dims of the input."""
    x1 = x[..., : x.shape[-1] // 2]
    x2 = x[..., x.shape[-1] // 2 :]
    return torch.cat((-x2, x1), dim=-1)


def apply_rotary_pos_emb(q: torch.Tensor, k: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
    """Apply rotary embeddings to query and key tensors."""
    q_embed = (q * cos) + (rotate_half(q) * sin)
    k_embed = (k * cos) + (rotate_half(k) * sin)
    return q_embed, k_embed


class GroupedQueryAttention(nn.Module):
    """Grouped Query Attention with optional sliding window"""
    def __init__(self, config: CWMConfig, layer_idx: int):
        super().__init__()
        self.config = config
        self.layer_idx = layer_idx
        self.hidden_size = config.hidden_size
        self.num_heads = config.num_attention_heads
        self.num_kv_heads = config.num_key_value_heads
        self.head_dim = config.head_dim
        self.num_key_value_groups = self.num_heads // self.num_kv_heads

        # Determine attention type for this layer
        self.is_sliding = config.layer_types[layer_idx] == "sliding_attention"
        self.window_size = config.sliding_window if self.is_sliding else config.max_position_embeddings

        # Projections
        self.q_proj = nn.Linear(self.hidden_size, self.num_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(self.hidden_size, self.num_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(self.hidden_size, self.num_kv_heads * self.head_dim, bias=False)
        self.o_proj = nn.Linear(self.num_heads * self.head_dim, self.hidden_size, bias=False)

        self.rotary_emb = RotaryEmbedding(config)

    def forward(
        self,
        hidden_states: torch.Tensor,
        position_ids: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
        past_key_value: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
        use_cache: bool = True,
    ) -> Tuple[torch.Tensor, Optional[Tuple[torch.Tensor, torch.Tensor]]]:
        batch_size, seq_len, _ = hidden_states.shape

        # Project to Q, K, V
        query = self.q_proj(hidden_states)
        key = self.k_proj(hidden_states)
        value = self.v_proj(hidden_states)

        # Reshape for multi-head attention
        query = query.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        key = key.view(batch_size, seq_len, self.num_kv_heads, self.head_dim).transpose(1, 2)
        value = value.view(batch_size, seq_len, self.num_kv_heads, self.head_dim).transpose(1, 2)

        # Apply rotary embeddings
        cos, sin = self.rotary_emb(query, position_ids)
        query, key = apply_rotary_pos_emb(query.transpose(1, 2), key.transpose(1, 2), cos, sin)
        query = query.transpose(1, 2)
        key = key.transpose(1, 2)

        # Handle KV cache
        if past_key_value is not None:
            past_key, past_value = past_key_value
            key = torch.cat([past_key, key], dim=2)
            value = torch.cat([past_value, value], dim=2)

        # Update cache
        present_key_value = (key, value) if use_cache else None

        # Repeat KV heads for GQA
        key = key.repeat_interleave(self.num_key_value_groups, dim=1)
        value = value.repeat_interleave(self.num_key_value_groups, dim=1)

        # Compute attention scores
        scale = 1.0 / math.sqrt(self.head_dim)
        attn_weights = torch.matmul(query, key.transpose(-2, -1)) * scale

        # Apply sliding window mask if needed
        if self.is_sliding and key.shape[2] > self.window_size:
            # Create sliding window mask
            kv_len = key.shape[2]
            q_len = query.shape[2]

            # For generation, we only care about the last token attending to window
            if q_len == 1:
                # Keep only last window_size keys
                start_idx = max(0, kv_len - self.window_size)
                attn_weights = attn_weights[:, :, :, start_idx:]
                value = value[:, :, start_idx:, :]
                key = key[:, :, start_idx:, :]

        # Apply causal mask
        if attention_mask is not None:
            attn_weights = attn_weights + attention_mask

        # Softmax and dropout
        attn_weights = F.softmax(attn_weights, dim=-1, dtype=torch.float32).to(query.dtype)

        # Apply attention to values
        attn_output = torch.matmul(attn_weights, value)

        # Reshape and project output
        attn_output = attn_output.transpose(1, 2).contiguous()
        attn_output = attn_output.view(batch_size, seq_len, self.num_heads * self.head_dim)
        attn_output = self.o_proj(attn_output)

        return attn_output, present_key_value


class CWMFeedForward(nn.Module):
    """SwiGLU Feed-Forward Network"""
    def __init__(self, config: CWMConfig):
        super().__init__()
        self.hidden_size = config.hidden_size
        self.intermediate_size = config.intermediate_size

        self.gate_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=False)
        self.up_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=False)
        self.down_proj = nn.Linear(self.intermediate_size, self.hidden_size, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # SwiGLU activation
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class CWMDecoderLayer(nn.Module):
    """Single Transformer Decoder Layer"""
    def __init__(self, config: CWMConfig, layer_idx: int):
        super().__init__()
        self.self_attn = GroupedQueryAttention(config, layer_idx)
        self.mlp = CWMFeedForward(config)
        self.input_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)
        self.post_attention_layernorm = RMSNorm(config.hidden_size, config.rms_norm_eps)

    def forward(
        self,
        hidden_states: torch.Tensor,
        position_ids: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
        past_key_value: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
        use_cache: bool = True,
    ) -> Tuple[torch.Tensor, Optional[Tuple[torch.Tensor, torch.Tensor]]]:
        # Self-attention with residual
        residual = hidden_states
        hidden_states = self.input_layernorm(hidden_states)
        hidden_states, present_key_value = self.self_attn(
            hidden_states, position_ids, attention_mask, past_key_value, use_cache
        )
        hidden_states = residual + hidden_states

        # FFN with residual
        residual = hidden_states
        hidden_states = self.post_attention_layernorm(hidden_states)
        hidden_states = self.mlp(hidden_states)
        hidden_states = residual + hidden_states

        return hidden_states, present_key_value


class CWMModel(nn.Module):
    """CWM Transformer Model"""
    def __init__(self, config: CWMConfig):
        super().__init__()
        self.config = config

        self.embed_tokens = nn.Embedding(config.vocab_size, config.hidden_size)
        self.layers = nn.ModuleList([
            CWMDecoderLayer(config, i) for i in range(config.num_hidden_layers)
        ])
        self.norm = RMSNorm(config.hidden_size, config.rms_norm_eps)

    def forward(
        self,
        input_ids: torch.Tensor,
        position_ids: Optional[torch.Tensor] = None,
        attention_mask: Optional[torch.Tensor] = None,
        past_key_values: Optional[List[Tuple[torch.Tensor, torch.Tensor]]] = None,
        use_cache: bool = True,
    ) -> Tuple[torch.Tensor, Optional[List[Tuple[torch.Tensor, torch.Tensor]]]]:
        batch_size, seq_len = input_ids.shape

        # Embed tokens
        hidden_states = self.embed_tokens(input_ids)

        # Create position IDs if not provided
        if position_ids is None:
            past_len = past_key_values[0][0].shape[2] if past_key_values is not None else 0
            position_ids = torch.arange(past_len, past_len + seq_len, device=input_ids.device)
            position_ids = position_ids.unsqueeze(0).expand(batch_size, -1)

        # Create causal mask
        if attention_mask is None and seq_len > 1:
            attention_mask = torch.triu(
                torch.full((seq_len, seq_len), float('-inf'), device=input_ids.device),
                diagonal=1
            )
            attention_mask = attention_mask.unsqueeze(0).unsqueeze(0)

        # Process through layers
        present_key_values = [] if use_cache else None

        for i, layer in enumerate(self.layers):
            past_kv = past_key_values[i] if past_key_values is not None else None
            hidden_states, present_kv = layer(
                hidden_states, position_ids, attention_mask, past_kv, use_cache
            )
            if use_cache:
                present_key_values.append(present_kv)

        # Final norm
        hidden_states = self.norm(hidden_states)

        return hidden_states, present_key_values


class CWMForCausalLM(nn.Module):
    """CWM Model with Language Model Head"""
    def __init__(self, config: CWMConfig):
        super().__init__()
        self.config = config
        self.model = CWMModel(config)
        self.lm_head = nn.Linear(config.hidden_size, config.vocab_size, bias=False)

    def forward(
        self,
        input_ids: torch.Tensor,
        position_ids: Optional[torch.Tensor] = None,
        attention_mask: Optional[torch.Tensor] = None,
        past_key_values: Optional[List[Tuple[torch.Tensor, torch.Tensor]]] = None,
        use_cache: bool = True,
    ) -> Tuple[torch.Tensor, Optional[List[Tuple[torch.Tensor, torch.Tensor]]]]:
        hidden_states, present_key_values = self.model(
            input_ids, position_ids, attention_mask, past_key_values, use_cache
        )
        logits = self.lm_head(hidden_states)
        return logits, present_key_values

    @torch.no_grad()
    def generate(
        self,
        input_ids: torch.Tensor,
        max_new_tokens: int = 512,
        temperature: float = 0.6,
        top_p: float = 0.9,
        top_k: int = 50,
        do_sample: bool = True,
        eos_token_ids: List[int] = [128001, 128008, 128009],
    ) -> torch.Tensor:
        """Generate tokens autoregressively"""
        batch_size = input_ids.shape[0]
        device = input_ids.device

        # Initialize KV cache
        past_key_values = None
        generated_ids = input_ids.clone()

        for _ in range(max_new_tokens):
            # Forward pass (use only last token if we have cache)
            if past_key_values is not None:
                curr_input = generated_ids[:, -1:]
            else:
                curr_input = generated_ids

            logits, past_key_values = self(
                curr_input,
                past_key_values=past_key_values,
                use_cache=True
            )

            # Get logits for last position
            next_token_logits = logits[:, -1, :]

            if do_sample and temperature > 0:
                # Apply temperature
                next_token_logits = next_token_logits / temperature

                # Top-k filtering
                if top_k > 0:
                    indices_to_remove = next_token_logits < torch.topk(next_token_logits, top_k)[0][..., -1, None]
                    next_token_logits[indices_to_remove] = float('-inf')

                # Top-p (nucleus) filtering
                if top_p < 1.0:
                    sorted_logits, sorted_indices = torch.sort(next_token_logits, descending=True)
                    cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)

                    sorted_indices_to_remove = cumulative_probs > top_p
                    sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
                    sorted_indices_to_remove[..., 0] = 0

                    indices_to_remove = sorted_indices_to_remove.scatter(1, sorted_indices, sorted_indices_to_remove)
                    next_token_logits[indices_to_remove] = float('-inf')

                # Sample
                probs = F.softmax(next_token_logits, dim=-1)
                next_token = torch.multinomial(probs, num_samples=1)
            else:
                # Greedy decoding
                next_token = torch.argmax(next_token_logits, dim=-1, keepdim=True)

            # Append to generated
            generated_ids = torch.cat([generated_ids, next_token], dim=-1)

            # Check for EOS
            if next_token.item() in eos_token_ids:
                break

        return generated_ids

    @classmethod
    def from_pretrained(cls, model_path: str, device: str = "cuda", dtype: torch.dtype = torch.bfloat16):
        """Load model from HuggingFace format weights"""
        from safetensors import safe_open
        from glob import glob

        # Load config
        config_path = Path(model_path) / "config.json"
        config = CWMConfig.from_json(str(config_path))
        config.dtype = dtype

        # Create model
        model = cls(config)

        # Load weights from safetensors
        weight_files = sorted(glob(str(Path(model_path) / "*.safetensors")))

        state_dict = {}
        for wf in weight_files:
            with safe_open(wf, framework="pt", device="cpu") as f:
                for key in f.keys():
                    state_dict[key] = f.get_tensor(key)

        # Map HuggingFace keys to our model
        mapped_state_dict = {}
        for key, value in state_dict.items():
            new_key = key
            # Handle key mapping if needed
            if key.startswith("model."):
                new_key = key  # Already correct format
            mapped_state_dict[new_key] = value.to(dtype)

        # Load weights
        model.load_state_dict(mapped_state_dict, strict=False)
        model = model.to(device).to(dtype)
        model.eval()

        return model


# Memory estimation utility
def estimate_memory_usage(config: CWMConfig, batch_size: int = 1, seq_len: int = 4096) -> Dict[str, float]:
    """Estimate memory usage in GB"""
    # Model parameters
    embed_params = config.vocab_size * config.hidden_size

    per_layer_params = (
        # Attention projections
        config.hidden_size * config.num_attention_heads * config.head_dim +  # Q
        config.hidden_size * config.num_key_value_heads * config.head_dim +  # K
        config.hidden_size * config.num_key_value_heads * config.head_dim +  # V
        config.num_attention_heads * config.head_dim * config.hidden_size +  # O
        # FFN
        config.hidden_size * config.intermediate_size * 3 +  # gate, up, down
        # LayerNorms
        config.hidden_size * 2
    )

    total_params = embed_params + per_layer_params * config.num_hidden_layers + config.hidden_size
    lm_head_params = config.hidden_size * config.vocab_size
    total_params += lm_head_params

    # Memory in GB (assuming bfloat16 = 2 bytes)
    model_memory = total_params * 2 / (1024**3)

    # KV cache memory
    kv_cache_per_layer = batch_size * seq_len * config.num_key_value_heads * config.head_dim * 2 * 2  # K and V, bfloat16
    kv_cache_total = kv_cache_per_layer * config.num_hidden_layers / (1024**3)

    # Activation memory (rough estimate)
    activation_memory = batch_size * seq_len * config.hidden_size * 2 * 4 / (1024**3)  # 4x for gradients etc

    return {
        "model_parameters": total_params,
        "model_memory_gb": model_memory,
        "kv_cache_memory_gb": kv_cache_total,
        "activation_memory_gb": activation_memory,
        "total_estimate_gb": model_memory + kv_cache_total + activation_memory
    }


if __name__ == "__main__":
    # Test configuration
    config = CWMConfig()

    print("CWM Configuration:")
    print(f"  Hidden size: {config.hidden_size}")
    print(f"  Layers: {config.num_hidden_layers}")
    print(f"  Attention heads: {config.num_attention_heads}")
    print(f"  KV heads: {config.num_key_value_heads}")
    print(f"  Max context: {config.max_position_embeddings}")

    print("\nMemory Estimation:")
    mem = estimate_memory_usage(config, batch_size=1, seq_len=8192)
    for k, v in mem.items():
        if "memory" in k or "estimate" in k:
            print(f"  {k}: {v:.2f} GB")
        else:
            print(f"  {k}: {v:,}")

    print("\nLayer types (first 16):")
    for i, t in enumerate(config.layer_types[:16]):
        print(f"  Layer {i}: {t}")
