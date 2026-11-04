#!/usr/bin/env python3
"""Gate-5 event-distribution and uncertainty-separation audit for Round 631."""

from __future__ import annotations

import argparse,copy,hashlib,json,runpy,sys
from pathlib import Path
from typing import Any,Callable
import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity,load_round631_spec,tensorize_scene  # noqa:E402
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore,PhysicsGraphConfig,ensemble_distribution  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402

def batch(payload:dict[str,Any],capacity:CoreCapacity):
 item=tensorize_scene(payload,capacity);return {k:torch.from_numpy(v).unsqueeze(0) for k,v in item.arrays().items() if k!="goal_tolerance"}
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except ContractValidationError:return True
 return False
def members():
 result=[]
 for member_id,seed in enumerate((101,211,307),start=1):
  model=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=member_id));model.deterministic_initialize(seed);model.eval();result.append(model)
 return result

def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
 spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"];payload=fixture("mobile-manipulator",True);value=batch(payload,capacity);analytic=value["body"][...,:13].clone();ensemble=members()
 with torch.no_grad():distribution=ensemble_distribution(ensemble,value,analytic)
 valid_bodies=value["body_mask"];valid_contacts=value["contact_mask"];contact_prob=distribution["contact_mode_probabilities"][:,:,valid_contacts[0]];body_prob=distribution["body_contact_probabilities"][:,:,valid_bodies[0]]
 intervention=copy.deepcopy(payload);intervention["contacts"][0]["gap"]=-0.02;intervention["contacts"][0]["impulse"]=[0.8,0.0,0.0];intervened=batch(intervention,capacity)
 with torch.no_grad():changed=ensemble_distribution(ensemble,intervened,intervened["body"][...,:13].clone())
 checks={
  "three_unique_epistemic_members":distribution["epistemic_member_identities"].tolist()==[1,2,3],
  "member_state_shape":tuple(distribution["member_next_body"].shape)==(1,3,16,13),
  "mean_state_shape":tuple(distribution["next_body_mean"].shape)==(1,16,13),
  "epistemic_scale_separate_shape":tuple(distribution["epistemic_std"].shape)==(1,16,13),
  "aleatoric_scale_separate_shape":tuple(distribution["member_aleatoric_scale"].shape)==(1,3,16,12),
  "aleatoric_positive":bool(torch.all(distribution["member_aleatoric_scale"][:,:,valid_bodies[0]]>0.0)),
  "epistemic_disagreement_nonzero":bool(torch.any(distribution["epistemic_std"][:,valid_bodies[0]]>1e-7)),
  "contact_probabilities_normalized":bool(torch.allclose(contact_prob.sum(-1),torch.ones_like(contact_prob.sum(-1)),rtol=0.0,atol=1e-6)),
  "body_event_probabilities_normalized":bool(torch.allclose(body_prob.sum(-1),torch.ones_like(body_prob.sum(-1)),rtol=0.0,atol=1e-6)),
  "constraint_probabilities_bounded":bool(torch.all((distribution["constraint_violation_probabilities"]>=0.0)&(distribution["constraint_violation_probabilities"]<=1.0))),
  "feasibility_probabilities_bounded":bool(torch.all((distribution["member_feasibility_probabilities"]>=0.0)&(distribution["member_feasibility_probabilities"]<=1.0))),
  "contact_intervention_changes_event_distribution":not torch.allclose(distribution["contact_mode_probabilities"][:,:,0],changed["contact_mode_probabilities"][:,:,0],rtol=0.0,atol=1e-7),
  "mean_quaternions_normalized":bool(torch.allclose(torch.linalg.vector_norm(distribution["next_body_mean"][...,3:7][valid_bodies],dim=-1),torch.ones(int(valid_bodies.sum())),rtol=0.0,atol=1e-6)),
  "no_scalar_confidence_field":"confidence" not in distribution and "model_confidence" not in distribution,
  "all_distribution_outputs_finite":all(bool(torch.isfinite(v).all()) for v in distribution.values() if torch.is_floating_point(v)),
 }
 duplicate=members();duplicate[2]=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=2));duplicate[2].deterministic_initialize(401);checks["duplicate_member_identity_refused"]=refused(lambda:ensemble_distribution(duplicate,value,analytic))
 checks["undersized_ensemble_refused"]=refused(lambda:ensemble_distribution(ensemble[:2],value,analytic))
 poisoned=members()
 with torch.no_grad():next(poisoned[0].parameters()).view(-1)[0]=float("nan")
 checks["nonfinite_member_refused"]=refused(lambda:ensemble_distribution(poisoned,value,analytic))
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round631.event-uncertainty-heads-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"ensemble_members":3,"epistemic_member_ids":[1,2,3],"event_heads":["body_contact","contact_mode","constraint_violation","feasibility"],"uncertainty_heads":["aleatoric_scale","epistemic_disagreement"],"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
