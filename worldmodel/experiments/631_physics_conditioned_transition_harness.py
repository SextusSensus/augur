#!/usr/bin/env python3
"""Gate-4 bounded analytic-plus-learned transition audit for Round 631."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import runpy
import sys
from pathlib import Path
from typing import Any, Callable

import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity, load_round631_spec, tensorize_scene  # noqa:E402
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore,PhysicsGraphConfig  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402


def batch(payload:dict[str,Any],capacity:CoreCapacity):
    item=tensorize_scene(payload,capacity);return {k:torch.from_numpy(v).unsqueeze(0) for k,v in item.arrays().items() if k!="goal_tolerance"}
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except ContractValidationError:return True
    return False


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
    spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"];payload=fixture("mobile-manipulator",True);value=batch(payload,capacity);analytic=value["body"][...,:13].clone();valid=value["body_mask"]
    model=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=7));model.deterministic_initialize(631);model.eval()
    with torch.no_grad():output=model(value,analytic)
    residual=output["bounded_residual"][valid];bounds=torch.tensor([.25]*3+[.5]*3+[1.0]*3+[2.0]*3)
    quaternion_norm=torch.linalg.vector_norm(output["next_body"][...,3:7][valid],dim=-1)
    changed=copy.deepcopy(payload);changed["action"]["values"][0]+=0.4;changed_value=batch(changed,capacity)
    with torch.no_grad():changed_output=model(changed_value,changed_value["body"][...,:13].clone())
    reduction=BodyConditionedPhysicsGraphCore();reduction.deterministic_initialize(631);reduction.zero_learned_transition();reduction.eval()
    with torch.no_grad():reduced=reduction(value,analytic)
    shifted=analytic.clone();shifted[...,0]+=0.125
    with torch.no_grad():shifted_output=reduction(value,shifted)
    checks={
      "next_body_shape":tuple(output["next_body"].shape)==(1,16,13),
      "bounded_residual_shape":tuple(output["bounded_residual"].shape)==(1,16,12),
      "residual_within_dimensioned_bounds":bool(torch.all(torch.abs(residual)<=bounds+1e-7)),
      "valid_quaternions_normalized":bool(torch.allclose(quaternion_norm,torch.ones_like(quaternion_norm),rtol=0.0,atol=1e-6)),
      "padded_next_state_exact_zero":bool(torch.all(output["next_body"][~valid]==0.0)),
      "aleatoric_scale_strictly_positive_on_valid_bodies":bool(torch.all(output["aleatoric_scale"][valid]>0.0)),
      "epistemic_member_identity_explicit":output["epistemic_member_identity"].tolist()==[[7]],
      "action_conditioned_transition_diverges":not torch.allclose(output["next_body"][valid],changed_output["next_body"][valid],rtol=0.0,atol=1e-7),
      "zero_correction_exact_analytic_reduction":torch.equal(reduced["next_body"],analytic*valid.unsqueeze(-1)),
      "analytic_proposal_shift_exactly_propagates":torch.equal(shifted_output["next_body"],shifted*valid.unsqueeze(-1)),
      "zero_correction_residual_exact_zero":bool(torch.all(reduced["bounded_residual"]==0.0)),
      "all_declared_heads_finite":all(bool(torch.isfinite(t).all()) for t in output.values() if torch.is_floating_point(t)),
    }
    nonfinite=analytic.clone();nonfinite[0,0,0]=float("nan");checks["nonfinite_analytic_refused"]=refused(lambda:model(value,nonfinite))
    bad_quaternion=analytic.clone();bad_quaternion[0,0,3:7]=torch.tensor([0.0,0.0,0.0,2.0]);checks["invalid_analytic_quaternion_refused"]=refused(lambda:model(value,bad_quaternion))
    missing=dict(value);missing.pop("contact");checks["missing_tensor_refused"]=refused(lambda:model(missing,analytic))
    bad_index={k:v.clone() for k,v in value.items()};bad_index["relation_index"][0,0]=torch.tensor([0,99]);checks["invalid_graph_reference_refused"]=refused(lambda:model(bad_index,analytic))
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round631.physics-conditioned-transition-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"model_parameters":sum(p.numel() for p in model.parameters()),"residual_bounds":{"position_m":.25,"rotation_rad":.5,"linear_velocity_m_s":1.0,"angular_velocity_rad_s":2.0},"epistemic_member_id":7,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())
