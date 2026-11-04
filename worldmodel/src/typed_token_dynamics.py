from __future__ import annotations

from typing import Any


def build_typed_token_dynamics(*, state_only: bool = False):
    try:
        import torch
        from torch import nn
    except ImportError as error:
        raise RuntimeError("PyTorch is required for typed token dynamics") from error

    class TypedTokenDynamics(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.state_only = bool(state_only)
            self.input_projection = nn.Linear(17, 32)
            layer = nn.TransformerEncoderLayer(
                d_model=32,
                nhead=4,
                dim_feedforward=64,
                dropout=0.0,
                activation="gelu",
                batch_first=True,
                norm_first=True,
            )
            self.core = nn.TransformerEncoder(layer, num_layers=2, enable_nested_tensor=False)
            self.output_head = nn.Linear(32, 1)

        @staticmethod
        def descriptor_features(descriptor):
            descriptor = descriptor.to(dtype=torch.float32)
            frequencies = torch.tensor(
                [0.73, 1.11, 1.47, 1.83, 2.19, 2.57, 2.93, 3.31],
                dtype=descriptor.dtype,
                device=descriptor.device,
            )
            angles = descriptor * frequencies
            return torch.cat((torch.sin(angles), torch.cos(angles)), dim=-1)

        def forward(self, values, descriptor):
            if descriptor.ndim == 2:
                descriptor = descriptor.unsqueeze(0).expand(values.shape[0], -1, -1)
            valid = descriptor[..., 0] > 0
            if self.state_only:
                valid = valid & (descriptor[..., 1] != 2)
            features = torch.cat((values.unsqueeze(-1), self.descriptor_features(descriptor)), dim=-1)
            encoded = self.input_projection(features)
            encoded = self.core(encoded, src_key_padding_mask=~valid)
            return self.output_head(encoded[:, :14]).squeeze(-1)

    return TypedTokenDynamics()


def typed_token_dynamics_manifest() -> dict[str, Any]:
    return {
        "id":"shared_typed_token_transformer_v1",
        "input_projection_features":17,
        "model_dimension":32,
        "attention_heads":4,
        "transformer_layers":2,
        "feedforward_dimension":64,
        "dropout":0.0,
        "activation":"gelu",
        "output":"shared_scalar_head_over_first_fourteen_state_tokens",
        "descriptor_encoding":"fixed_sine_cosine_over_eight_typed_fields",
        "conditioned_trainable_parameters":17697,
        "state_only_trainable_parameters":17697,
        "state_only_difference":"action_tokens_are_attention_masked",
    }


__all__ = ["build_typed_token_dynamics", "typed_token_dynamics_manifest"]
