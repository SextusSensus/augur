"""Executable nonvisual hierarchical relational world model for Round 672.

The shared core has no native-slot positional embedding. Native carriers are converted
to typed entity tokens by body/task adapters before this module is called.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class HierarchicalRelationalDynamicsConfig:
    width:int=128; heads:int=8; layers:int=3; feedforward:int=256; dropout:float=0.0
    entity_kinds:int=8; quantity_families:int=13; roles:int=6; topologies:int=8
    frames:int=24; relation_types:int=9; horizons:int=5; bodies:int=7; tasks:int=9
    adapter_bottleneck:int=32; max_tokens:int=32

def _torch():
    try: import torch
    except ImportError as exc: raise RuntimeError("PyTorch is required for the architecture probe and training") from exc
    return torch

def build_model(config:HierarchicalRelationalDynamicsConfig|None=None):
    torch=_torch();nn=torch.nn;cfg=config or HierarchicalRelationalDynamicsConfig()
    class Model(nn.Module):
        def __init__(self):
            super().__init__();w=cfg.width
            self.value_projection=nn.Linear(1,w)
            self.entity_embedding=nn.Embedding(cfg.entity_kinds,w,padding_idx=0)
            self.quantity_embedding=nn.Embedding(cfg.quantity_families,w,padding_idx=0)
            self.role_embedding=nn.Embedding(cfg.roles,w,padding_idx=0)
            self.topology_embedding=nn.Embedding(cfg.topologies,w,padding_idx=0)
            self.frame_embedding=nn.Embedding(cfg.frames,w,padding_idx=0)
            self.relation_embedding=nn.Embedding(cfg.relation_types,w,padding_idx=0)
            self.horizon_embedding=nn.Embedding(cfg.horizons,w)
            layer=nn.TransformerEncoderLayer(d_model=w,nhead=cfg.heads,dim_feedforward=cfg.feedforward,dropout=cfg.dropout,activation="gelu",batch_first=True,norm_first=True)
            self.shared_core=nn.TransformerEncoder(layer,num_layers=cfg.layers,norm=nn.LayerNorm(w))
            def adapter():return nn.Sequential(nn.LayerNorm(w),nn.Linear(w,cfg.adapter_bottleneck),nn.GELU(),nn.Linear(cfg.adapter_bottleneck,w))
            self.body_adapters=nn.ModuleList([adapter() for _ in range(cfg.bodies)])
            self.task_adapters=nn.ModuleList([adapter() for _ in range(cfg.tasks)])
            self.mean_head=nn.Linear(w,1);self.log_variance_head=nn.Linear(w,1)
            self.contact_head=nn.Linear(w,1);self.validity_head=nn.Linear(w,1)
        @staticmethod
        def _select_adapters(tokens,ids,adapters):
            out=torch.zeros_like(tokens)
            for index,module in enumerate(adapters):
                mask=ids==index
                if bool(mask.any()):out[mask]=module(tokens[mask])
            return out
        def forward(self,values,valid_mask,entity_kind,quantity_family,role_id,topology_id,frame_id,horizon_id,body_id,task_id,relation_index=None,relation_type=None,state_only=False,use_body_adapter=True,use_task_adapter=True):
            if values.ndim!=3 or values.shape[-1]!=1:raise ValueError("values must have shape [batch,tokens,1]")
            batch,tokens,_=values.shape
            if tokens>cfg.max_tokens or valid_mask.shape!=(batch,tokens):raise ValueError("token or mask shape differs")
            x=self.value_projection(values)+self.entity_embedding(entity_kind)+self.quantity_embedding(quantity_family)+self.role_embedding(role_id)+self.topology_embedding(topology_id)+self.frame_embedding(frame_id)
            x=x+self.horizon_embedding(horizon_id)[:,None,:]
            if use_body_adapter:x=x+self._select_adapters(x,body_id,self.body_adapters)
            if use_task_adapter:x=x+self._select_adapters(x,task_id,self.task_adapters)
            if relation_index is not None:
                if relation_type is None or relation_index.ndim!=3 or relation_index.shape[-1]!=2:raise ValueError("relation structure differs")
                rel=self.relation_embedding(relation_type);aggregate=torch.zeros_like(x)
                for b in range(batch):aggregate[b].index_add_(0,relation_index[b,:,1],rel[b])
                x=x+aggregate
            effective=valid_mask.bool()
            if state_only:effective=effective & (role_id!=2)
            y=self.shared_core(x,src_key_padding_mask=~effective)
            return {"mean":self.mean_head(y).squeeze(-1),"log_variance":self.log_variance_head(y).squeeze(-1).clamp(-10.0,6.0),"contact_logits":self.contact_head(y).squeeze(-1),"validity_logits":self.validity_head(y).squeeze(-1),"effective_mask":effective}
    return Model()

def parameter_inventory(model)->dict[str,int]:
    groups={"shared_core":0,"body_adapters":0,"task_adapters":0,"heads_and_embeddings":0}
    for name,param in model.named_parameters():
        key="body_adapters" if name.startswith("body_adapters") else "task_adapters" if name.startswith("task_adapters") else "shared_core" if name.startswith("shared_core") else "heads_and_embeddings"
        groups[key]+=param.numel()
    groups["total"]=sum(groups.values());return groups

def architecture_manifest()->dict[str,Any]:
    cfg=HierarchicalRelationalDynamicsConfig();model=build_model(cfg);inventory=parameter_inventory(model)
    return {"id":"hierarchical_relational_dynamics_v1","config":cfg.__dict__,"parameter_inventory":inventory,"shared_core_has_native_slot_position_embedding":False,"permutation_equivariant_without_relation_reindexing":True,"body_adapter_count":cfg.bodies,"task_adapter_count":cfg.tasks,"outputs":["mean","log_variance","contact_logits","validity_logits","effective_mask"],"aleatoric_uncertainty":"exp(log_variance)","epistemic_uncertainty":"fixed ensemble dispersion","physics_proposal":"external native-coordinate bounded residual path"}

__all__=["HierarchicalRelationalDynamicsConfig","architecture_manifest","build_model","parameter_inventory"]
