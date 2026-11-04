"""Round 671 typed-token dynamics architecture with explicit semantic masks."""
from __future__ import annotations
from typing import Any

def build_typed_token_dynamics_v2(*, state_only:bool=False):
    try:
        import torch
        from torch import nn
    except ImportError as error: raise RuntimeError("PyTorch is required for typed token dynamics") from error
    class TypedTokenDynamicsV2(nn.Module):
        def __init__(self):
            super().__init__(); self.state_only=bool(state_only)
            self.input_projection=nn.Linear(17,32)
            layer=nn.TransformerEncoderLayer(d_model=32,nhead=4,dim_feedforward=64,dropout=0.0,activation="gelu",batch_first=True,norm_first=True)
            self.core=nn.TransformerEncoder(layer,num_layers=2,enable_nested_tensor=False)
            self.output_head=nn.Linear(32,1)
        @staticmethod
        def descriptor_features(descriptor_codes):
            if descriptor_codes.shape[-1]!=8: raise ValueError("eight descriptor codes are required")
            descriptor_codes=descriptor_codes.to(dtype=torch.float32)
            frequencies=torch.tensor([0.73,1.11,1.47,1.83,2.19,2.57,2.93,3.31],dtype=descriptor_codes.dtype,device=descriptor_codes.device)
            angles=descriptor_codes*frequencies
            return torch.cat((torch.sin(angles),torch.cos(angles)),dim=-1)
        def forward(self,values,descriptor_codes,valid_mask,action_mask):
            if values.ndim!=2 or values.shape[1]!=28 or descriptor_codes.shape!=(*values.shape,8) or valid_mask.shape!=values.shape or action_mask.shape!=values.shape: raise ValueError("typed token tensor shape differs")
            if torch.any(action_mask & ~valid_mask): raise ValueError("action mask includes invalid token")
            attention_mask=valid_mask.to(dtype=torch.bool)
            if self.state_only: attention_mask=attention_mask & ~action_mask.to(dtype=torch.bool)
            features=torch.cat((values.unsqueeze(-1),self.descriptor_features(descriptor_codes)),dim=-1)
            encoded=self.input_projection(features)
            encoded=self.core(encoded,src_key_padding_mask=~attention_mask)
            return self.output_head(encoded[:,:14]).squeeze(-1)
    return TypedTokenDynamicsV2()

def typed_token_dynamics_v2_manifest()->dict[str,Any]:
    return {"id":"shared_typed_token_transformer_v2","input_projection_features":17,"descriptor_code_fields":["channel","quantity","unit","frame","topology","component","body","task"],"valid_mask_is_explicit":True,"action_mask_is_explicit":True,"model_dimension":32,"attention_heads":4,"transformer_layers":2,"feedforward_dimension":64,"dropout":0.0,"activation":"gelu","output":"one_scalar_over_each_of_first_fourteen_state_tokens","continuous_interpretation":"normalized_bounded_residual_mean","discrete_interpretation":"contact_logit","descriptor_encoding":"fixed_sine_cosine_over_eight_typed_fields","trainable_parameters":17697,"state_only_trainable_parameters":17697,"state_only_difference":"explicit_action_mask_removed_from_attention","task_and_body_descriptors_consumed":True}

__all__=["build_typed_token_dynamics_v2","typed_token_dynamics_v2_manifest"]
