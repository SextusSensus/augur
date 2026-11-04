#!/usr/bin/env python3
"""Gate-3 padding and graph-permutation audit for the Round 631 PyTorch core."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import runpy
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity, load_round631_spec, tensorize_scene  # noqa:E402
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore  # noqa:E402


def tensors(payload:dict[str,Any],capacity:CoreCapacity)->dict[str,torch.Tensor]:
    item=tensorize_scene(payload,capacity)
    return {k:torch.from_numpy(v).unsqueeze(0) for k,v in item.arrays().items() if k!="goal_tolerance"}


def analytic(value:dict[str,torch.Tensor])->torch.Tensor:return value["body"][...,:13].clone()
def close(a:torch.Tensor,b:torch.Tensor,tolerance:float=1e-6)->bool:return tuple(a.shape)==tuple(b.shape) and bool(torch.allclose(a,b,rtol=0.0,atol=tolerance))
def model_outputs(model,value):
    with torch.no_grad():return model(value,analytic(value))


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
    spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"]
    base=fixture("mobile-manipulator",True)
    base["joints"].append({"body_indices":[1,2],"type":2,"axis":[0.0,1.0,0.0],"position":-0.2,"velocity":0.1,"effort":0.3,"lower":-1.0,"upper":1.0,"velocity_limit":1.5,"effort_limit":6.0,"valid":True})
    base["contacts"].append({"body_indices":[0,2],"point":[0.4,0.0,0.0],"normal":[0.0,0.0,1.0],"gap":0.01,"relative_velocity":[0.0,0.0,-0.1],"impulse":[0.0,0.0,0.05],"friction":0.4,"valid":True})
    original=tensors(base,capacity);model=BodyConditionedPhysicsGraphCore();model.deterministic_initialize(631);model.eval();reference=model_outputs(model,original)
    ordered=copy.deepcopy(base);ordered["relations"].reverse();ordered["joints"].reverse();ordered["contacts"].reverse();ordered_t=tensors(ordered,capacity);ordered_o=model_outputs(model,ordered_t)
    valid_bodies=int(original["body_mask"].sum());valid_contacts=int(original["contact_mask"].sum())
    checks={
      "relation_joint_order_body_equivariant":close(reference["next_body"][:,:valid_bodies],ordered_o["next_body"][:,:valid_bodies]),
      "relation_joint_order_uncertainty_equivariant":close(reference["aleatoric_scale"][:,:valid_bodies],ordered_o["aleatoric_scale"][:,:valid_bodies]),
      "contact_logits_follow_contact_permutation":close(reference["contact_mode_logits"][:,:valid_contacts],torch.flip(ordered_o["contact_mode_logits"][:,:valid_contacts],[1])),
      "global_value_edge_order_invariant":close(reference["goal_conditioned_action_value"],ordered_o["goal_conditioned_action_value"]),
      "global_feasibility_edge_order_invariant":close(reference["feasibility_logit"],ordered_o["feasibility_logit"]),
    }
    permutation=[2,0,1];old_to_new={old:new for new,old in enumerate(permutation)};body_p=copy.deepcopy(base);body_p["bodies"]=[body_p["bodies"][old] for old in permutation]
    for family in ("relations","joints","contacts"):
      for item in body_p[family]:item["body_indices"]=[old_to_new[x] for x in item["body_indices"]]
    permuted=tensors(body_p,capacity);permuted_o=model_outputs(model,permuted);new_for_old=torch.tensor([old_to_new[i] for i in range(valid_bodies)])
    checks.update({
      "body_permutation_next_state_equivariant":close(reference["next_body"][:,:valid_bodies],permuted_o["next_body"][:,new_for_old]),
      "body_permutation_uncertainty_equivariant":close(reference["aleatoric_scale"][:,:valid_bodies],permuted_o["aleatoric_scale"][:,new_for_old]),
      "body_permutation_contact_head_equivariant":close(reference["body_contact_logits"][:,:valid_bodies],permuted_o["body_contact_logits"][:,new_for_old]),
      "body_permutation_global_value_invariant":close(reference["goal_conditioned_action_value"],permuted_o["goal_conditioned_action_value"]),
    })
    padded={k:v.clone() for k,v in original.items()};generator=torch.Generator().manual_seed(19)
    padded["body_type"][:,valid_bodies:]=torch.randint(0,255,padded["body_type"][:,valid_bodies:].shape,generator=generator)
    for feature,index,kind,mask in (("relation","relation_index","relation_type","relation_mask"),("joint","joint_index","joint_type","joint_mask")):
      count=int(padded[mask].sum());padded[feature][:,count:]=torch.randn(padded[feature][:,count:].shape,generator=generator);padded[index][:,count:]=torch.randint(0,valid_bodies,padded[index][:,count:].shape,generator=generator);padded[kind][:,count:]=torch.randint(0,255,padded[kind][:,count:].shape,generator=generator)
    count=valid_contacts;padded["contact"][:,count:]=torch.randn(padded["contact"][:,count:].shape,generator=generator);padded["contact_index"][:,count:]=torch.randint(0,valid_bodies,padded["contact_index"][:,count:].shape,generator=generator)
    padded_o=model_outputs(model,padded)
    checks.update({
      "padding_body_outputs_inert":close(reference["next_body"],padded_o["next_body"]),
      "padding_uncertainty_inert":close(reference["aleatoric_scale"],padded_o["aleatoric_scale"]),
      "padding_global_heads_inert":close(reference["goal_conditioned_action_value"],padded_o["goal_conditioned_action_value"]) and close(reference["feasibility_logit"],padded_o["feasibility_logit"]),
    })
    second=BodyConditionedPhysicsGraphCore();second.deterministic_initialize(631);second.eval();second_o=model_outputs(second,original);checks["seeded_initialization_exact_replay"]=all(torch.equal(reference[k],second_o[k]) for k in reference)
    checks["masked_outputs_exact_zero"]=bool(torch.all(reference["next_body"][:,valid_bodies:]==0)) and bool(torch.all(reference["contact_mode_logits"][:,valid_contacts:]==0))
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round631.graph-mask-permutation-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"body_permutation":permutation,"relation_permutations":1,"joint_permutations":1,"contact_permutations":1,"tolerance":1e-6,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"model_parameters":sum(p.numel() for p in model.parameters()),"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())
