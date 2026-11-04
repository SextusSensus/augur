#!/usr/bin/env python3
"""Gate-8 scientific reductions and proper-frame audit for Round 631."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import runpy
import sys
from pathlib import Path
from typing import Any

import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity,load_round631_spec,tensorize_scene  # noqa:E402
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore,PhysicsGraphConfig  # noqa:E402


def batch(payload:dict[str,Any],capacity:CoreCapacity)->dict[str,torch.Tensor]:
    item=tensorize_scene(payload,capacity)
    return {k:torch.from_numpy(v).unsqueeze(0) for k,v in item.arrays().items() if k!="goal_tolerance"}


def qmul(left:torch.Tensor,right:torch.Tensor)->torch.Tensor:
    lx,ly,lz,lw=left.unbind(-1);rx,ry,rz,rw=right.unbind(-1)
    return torch.stack((lw*rx+lx*rw+ly*rz-lz*ry,lw*ry-lx*rz+ly*rw+lz*rx,lw*rz+lx*ry-ly*rx+lz*rw,lw*rw-lx*rx-ly*ry-lz*rz),-1)


def rotate(q:torch.Tensor,v:torch.Tensor)->torch.Tensor:
    while q.ndim<v.ndim:q=q.unsqueeze(1)
    xyz=q[...,:3].expand(*v.shape[:-1],3);w=q[...,3:4].expand(*v.shape[:-1],1)
    cross=2.0*torch.cross(xyz,v,dim=-1)
    return v+w*cross+torch.cross(xyz,cross,dim=-1)


def transform_quaternion(qframe:torch.Tensor,value:torch.Tensor)->torch.Tensor:
    q=qframe
    while q.ndim<value.ndim:q=q.unsqueeze(1)
    result=qmul(q.expand_as(value),value)
    return torch.where(result[...,3:4]<0.0,-result,result)


def proper_frame(value:dict[str,torch.Tensor],analytic:torch.Tensor,q:torch.Tensor,t:torch.Tensor):
    transformed={k:v.clone() for k,v in value.items()}
    transformed["body"][...,:3]=rotate(q,value["body"][...,:3])+t.unsqueeze(1)
    transformed["body"][...,3:7]=transform_quaternion(q,value["body"][...,3:7])
    transformed["body"][...,7:10]=rotate(q,value["body"][...,7:10])
    transformed["body"][...,10:13]=rotate(q,value["body"][...,10:13])
    transformed["body"]*=value["body_mask"].unsqueeze(-1)
    for start in (0,7,10):transformed["relation"][...,start:start+3]=rotate(q,value["relation"][...,start:start+3])
    transformed["relation"]*=value["relation_mask"].unsqueeze(-1)
    transformed["joint"][...,:3]=rotate(q,value["joint"][...,:3]);transformed["joint"]*=value["joint_mask"].unsqueeze(-1)
    transformed["contact"][...,:3]=rotate(q,value["contact"][...,:3])+t.unsqueeze(1)
    for start in (3,7,10):transformed["contact"][...,start:start+3]=rotate(q,value["contact"][...,start:start+3])
    transformed["contact"]*=value["contact_mask"].unsqueeze(-1)
    proposal=analytic.clone();proposal[...,:3]=rotate(q,analytic[...,:3])+t.unsqueeze(1);proposal[...,3:7]=transform_quaternion(q,analytic[...,3:7]);proposal[...,7:10]=rotate(q,analytic[...,7:10]);proposal[...,10:13]=rotate(q,analytic[...,10:13]);proposal*=value["body_mask"].unsqueeze(-1)
    return transformed,proposal


def aligned(a:torch.Tensor,b:torch.Tensor)->torch.Tensor:
    sign=torch.where(torch.sum(a*b,dim=-1,keepdim=True)<0.0,-1.0,1.0)
    return b*sign


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
    spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"]
    value=batch(fixture("mobile-manipulator",True),capacity);mask=value["body_mask"];dt=value["duration_s"].view(-1,1,1)
    analytic=value["body"][...,:13].clone();analytic[...,:3]+=value["body"][...,7:10]*dt;analytic*=mask.unsqueeze(-1)
    model=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=8));model.deterministic_initialize(6318);model.eval()
    reduction=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=80));reduction.deterministic_initialize(6318);reduction.zero_learned_transition();reduction.eval()
    with torch.no_grad():ordinary=model(value,analytic);free=reduction(value,analytic)

    angle=0.73;axis=torch.tensor([[0.3,-0.4,0.8660254]],dtype=torch.float32);axis=axis/torch.linalg.vector_norm(axis,dim=-1,keepdim=True);q=torch.cat((axis*math.sin(angle/2),torch.full((1,1),math.cos(angle/2))),dim=-1);translation=torch.tensor([[1.25,-0.75,0.4]])
    framed,framed_analytic=proper_frame(value,analytic,q,translation)
    with torch.no_grad():framed_output=model(framed,framed_analytic)
    expected_next=analytic.clone();expected_next[...,:3]=rotate(q,ordinary["next_body"][...,:3])+translation.unsqueeze(1);expected_next[...,3:7]=transform_quaternion(q,ordinary["next_body"][...,3:7]);expected_next[...,7:10]=rotate(q,ordinary["next_body"][...,7:10]);expected_next[...,10:13]=rotate(q,ordinary["next_body"][...,10:13]);expected_next*=mask.unsqueeze(-1)
    expected_residual=torch.cat(tuple(rotate(q,ordinary["bounded_residual"][...,start:start+3]) for start in (0,3,6,9)),dim=-1)*mask.unsqueeze(-1)

    action_changed={k:v.clone() for k,v in value.items()};action_changed["action"][0,0]+=0.35
    articulated_changed={k:v.clone() for k,v in value.items()};articulated_changed["joint"][0,0,3]+=0.2
    contact_changed={k:v.clone() for k,v in value.items()};contact_changed["contact"][0,0,6]-=0.03;contact_changed["contact"][0,0,10:13]+=torch.tensor([0.2,0.0,0.1])
    pushed=analytic.clone();object_index=int(mask.sum())-1;impulse=torch.tensor([0.18,-0.04,0.0]);mass=value["body"][0,object_index,13];pushed[0,object_index,7:10]+=impulse/mass;pushed[0,object_index,:3]+=pushed[0,object_index,7:10]*value["duration_s"][0,0]
    padding={k:v.clone() for k,v in value.items()};padding["relation"][0,-1]=torch.linspace(-3,3,13);padding["joint"][0,-1]=torch.linspace(-2,2,10);padding["contact"][0,-1]=torch.linspace(-1,1,14)
    with torch.no_grad():
        action_output=model(action_changed,analytic);articulated_output=model(articulated_changed,analytic);contact_output=model(contact_changed,analytic);push_output=reduction(value,pushed);padding_output=model(padding,analytic)

    valid=mask.unsqueeze(-1);atol=2e-5
    checks={
      "free_motion_position_integrates_velocity":torch.equal(free["next_body"][...,:3],analytic[...,:3]*valid),
      "free_motion_zero_correction_exact":torch.equal(free["next_body"],analytic*valid),
      "free_motion_velocity_preserved":torch.equal(free["next_body"][...,7:13],analytic[...,7:13]*valid),
      "articulated_joint_intervention_changes_consequence":not torch.allclose(ordinary["next_body"][mask],articulated_output["next_body"][mask],atol=1e-7,rtol=0.0),
      "typed_action_intervention_changes_consequence":not torch.allclose(ordinary["next_body"][mask],action_output["next_body"][mask],atol=1e-7,rtol=0.0),
      "support_contact_intervention_changes_event_head":not torch.allclose(ordinary["contact_mode_logits"][value["contact_mask"]],contact_output["contact_mode_logits"][value["contact_mask"]],atol=1e-7,rtol=0.0),
      "object_push_impulse_changes_velocity":bool(torch.linalg.vector_norm(push_output["next_body"][0,object_index,7:10]-free["next_body"][0,object_index,7:10])>0.0),
      "object_push_zero_correction_exact":torch.equal(push_output["next_body"],pushed*valid),
      "masked_edge_values_inert":torch.allclose(ordinary["next_body"],padding_output["next_body"],atol=0.0,rtol=0.0),
      "proper_frame_next_position_equivariant":torch.allclose(framed_output["next_body"][...,:3],expected_next[...,:3],atol=atol,rtol=0.0),
      "proper_frame_next_orientation_equivariant":torch.allclose(aligned(expected_next[...,3:7],framed_output["next_body"][...,3:7]),expected_next[...,3:7],atol=atol,rtol=0.0),
      "proper_frame_next_linear_velocity_equivariant":torch.allclose(framed_output["next_body"][...,7:10],expected_next[...,7:10],atol=atol,rtol=0.0),
      "proper_frame_next_angular_velocity_equivariant":torch.allclose(framed_output["next_body"][...,10:13],expected_next[...,10:13],atol=atol,rtol=0.0),
      "proper_frame_dimensioned_residual_equivariant":torch.allclose(framed_output["bounded_residual"],expected_residual,atol=atol,rtol=0.0),
      "proper_frame_contact_events_invariant":torch.allclose(framed_output["contact_mode_logits"],ordinary["contact_mode_logits"],atol=atol,rtol=0.0),
      "proper_frame_constraint_events_invariant":torch.allclose(framed_output["constraint_violation_logits"],ordinary["constraint_violation_logits"],atol=atol,rtol=0.0),
      "proper_frame_value_invariant":torch.allclose(framed_output["goal_conditioned_action_value"],ordinary["goal_conditioned_action_value"],atol=atol,rtol=0.0),
      "proper_frame_feasibility_invariant":torch.allclose(framed_output["feasibility_logit"],ordinary["feasibility_logit"],atol=atol,rtol=0.0),
      "proper_frame_aleatoric_representation_invariant":torch.allclose(framed_output["aleatoric_scale"],ordinary["aleatoric_scale"],atol=atol,rtol=0.0),
      "all_scientific_outputs_finite":all(bool(torch.isfinite(x).all()) for output in (ordinary,framed_output,action_output,articulated_output,contact_output,push_output) for x in output.values() if torch.is_floating_point(x)),
    }
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round631.scientific-reduction-frame-evidence.v1","status":"pass","seal_gate":8,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"model_parameters":sum(p.numel() for p in model.parameters()),"proper_frame":{"rotation_angle_rad":angle,"translation_m":translation.squeeze(0).tolist(),"absolute_tolerance":atol},"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())
