#!/usr/bin/env python3
"""Gate-6 recurrent action-conditioned causal branching audit for Round 631."""

from __future__ import annotations

import argparse,hashlib,json,runpy,sys
from pathlib import Path
from typing import Any,Callable
import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity,load_round631_spec,tensorize_scene  # noqa:E402
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore,PhysicsGraphConfig,counterfactual_rollout  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402

def batch(payload:dict[str,Any],capacity:CoreCapacity):
 item=tensorize_scene(payload,capacity);return {k:torch.from_numpy(v).unsqueeze(0) for k,v in item.arrays().items() if k!="goal_tolerance"}
def models():
 result=[]
 for member,seed in ((1,101),(2,211),(3,307)):
  model=BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(epistemic_member_id=member));model.deterministic_initialize(seed);model.eval();result.append(model)
 return result
def analytic_provider(current,step):
 proposal=current["body"][...,:13].clone();dt=current["duration_s"].view(-1,1,1);root_velocity=proposal[:,0,7:10]+current["action"][:,:3]*dt[:,0,:];proposal[:,0,7:10]=root_velocity;proposal[:,:,:3]=proposal[:,:,:3]+proposal[:,:,7:10]*dt;return proposal*current["body_mask"].unsqueeze(-1)
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except ContractValidationError:return True
 return False

def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
 spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"];payload=fixture("mobile-manipulator",True);initial=batch(payload,capacity);snapshot={k:v.clone() for k,v in initial.items()};actions=torch.zeros((8,32));masks=torch.zeros((8,32),dtype=torch.bool)
 vectors=[(-.4,0.,0.),(-.2,.2,0.),(0.,.4,0.),(.2,.2,0.),(.4,0.,0.),(.2,-.2,0.),(0.,-.4,0.),(-.2,-.2,0.)]
 for index,vector in enumerate(vectors):actions[index,:3]=torch.tensor(vector);masks[index,:3]=True
 provider_id=hashlib.sha256(b"round631-test-analytic-provider-v1").hexdigest();parent=payload["identity"]["state_receipt"]
 with torch.no_grad():result=counterfactual_rollout(models(),initial,actions,masks,8,analytic_provider,provider_id,parent);replay=counterfactual_rollout(models(),initial,actions,masks,8,analytic_provider,provider_id,parent)
 receipts=[item for branch in result["branch_receipts"] for item in branch];final=result["steps"][-1]["next_body_mean"][:,0,:3]
 lineage_valid=True
 for branch in range(8):
  expected=parent
  for step in range(8):
   row=result["steps"][step]["lineage"][branch];lineage_valid &= row["parent"]==expected and row["action"]==result["action_receipts"][branch] and row["step"]==step+1 and row["analytic_provider"]==provider_id and row["epistemic_members"]==[1,2,3];expected=result["branch_receipts"][branch][step]
 checks={
  "eight_actions":result["action_count"]==8,
  "eight_recurrent_steps":result["horizon"]==8 and len(result["steps"])==8,
  "immutable_parent":all(torch.equal(initial[k],snapshot[k]) for k in initial),
  "actions_distinct":len(set(result["action_receipts"]))==8,
  "all_branch_step_receipts_unique":len(receipts)==64 and len(set(receipts))==64,
  "hash_linked_lineage_exact":bool(lineage_valid),
  "analytic_provider_bound":result["analytic_provider_identity"]==provider_id,
  "epistemic_members_bound":result["epistemic_member_identities"]==[1,2,3],
  "action_conditioned_final_states_diverge":float(torch.max(torch.cdist(final,final)))>1e-3,
  "all_step_distributions_finite":all(bool(torch.isfinite(step[key]).all()) for step in result["steps"] for key in ("next_body_mean","epistemic_std","member_aleatoric_scale","contact_mode_probabilities","constraint_violation_probabilities","member_action_values","member_feasibility_probabilities")),
  "deterministic_receipt_replay":result["branch_receipts"]==replay["branch_receipts"],
  "deterministic_state_replay":all(torch.equal(result["steps"][i]["next_body_mean"],replay["steps"][i]["next_body_mean"]) for i in range(8)),
  "no_physical_authority":result["physical_execution_authorized"] is False,
 }
 checks["too_few_actions_refused"]=refused(lambda:counterfactual_rollout(models(),initial,actions[:7],masks[:7],8,analytic_provider,provider_id,parent))
 checks["too_short_horizon_refused"]=refused(lambda:counterfactual_rollout(models(),initial,actions,masks,7,analytic_provider,provider_id,parent))
 duplicate=actions.clone();duplicate[7]=duplicate[0];checks["duplicate_action_refused"]=refused(lambda:counterfactual_rollout(models(),initial,duplicate,masks,8,analytic_provider,provider_id,parent))
 bad_values=actions.clone();bad_values[0,31]=1.;checks["masked_action_value_refused"]=refused(lambda:counterfactual_rollout(models(),initial,bad_values,masks,8,analytic_provider,provider_id,parent))
 checks["invalid_provider_identity_refused"]=refused(lambda:counterfactual_rollout(models(),initial,actions,masks,8,analytic_provider,"bad",parent))
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result_evidence={"schema":"worldmodel.round631.counterfactual-rollout-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"actions":8,"recurrent_steps":8,"branch_step_receipts":64,"analytic_provider_identity":provider_id,"epistemic_member_ids":[1,2,3],"maximum_final_branch_separation_m":float(torch.max(torch.cdist(final,final))),"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result_evidence["evidence_identity"]=hashlib.sha256(json.dumps(result_evidence,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result_evidence,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
