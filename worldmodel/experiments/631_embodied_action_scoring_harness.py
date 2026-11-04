#!/usr/bin/env python3
"""Gate-7 receipt-bound embodied action-scoring and abstention audit."""

from __future__ import annotations

import argparse,copy,hashlib,json,runpy,sys
from pathlib import Path
from typing import Callable,Any
import torch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity,load_round631_spec  # noqa:E402
from src.body_conditioned_physics_graph import ActionScoringPolicy,counterfactual_rollout,score_counterfactual_actions  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402

def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except ContractValidationError:return True
 return False

def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
 spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"]);helpers=runpy.run_path(str(ROOT/"experiments/631_counterfactual_rollout_harness.py"));fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"];payload=fixture("mobile-manipulator",True);initial=helpers["batch"](payload,capacity);actions=torch.zeros((8,32));masks=torch.zeros((8,32),dtype=torch.bool);vectors=[(-.4,0.,0.),(-.2,.2,0.),(0.,.4,0.),(.2,.2,0.),(.4,0.,0.),(.2,-.2,0.),(0.,-.4,0.),(-.2,-.2,0.)]
 for i,v in enumerate(vectors):actions[i,:3]=torch.tensor(v);masks[i,:3]=True
 provider_id=hashlib.sha256(b"round631-test-analytic-provider-v1").hexdigest();ids=[f"candidate-{i}" for i in range(8)]
 with torch.no_grad():rollout=counterfactual_rollout(helpers["models"](),initial,actions,masks,8,helpers["analytic_provider"],provider_id,payload["identity"]["state_receipt"]);scored=score_counterfactual_actions(rollout,ids,[True]*8)
 selected=scored["selected_proposal"]["candidate_id"];supported=[True]*8;supported[ids.index(selected)]=False;fallback=score_counterfactual_actions(rollout,ids,supported);all_denied=score_counterfactual_actions(rollout,ids,[False]*8);strict=score_counterfactual_actions(rollout,ids,[True]*8,ActionScoringPolicy(minimum_member_feasibility=1.0))
 changed_payload=copy.deepcopy(payload);changed_payload["goal"]["target"][0]=-1.0;changed_initial=helpers["batch"](changed_payload,capacity)
 with torch.no_grad():changed_rollout=counterfactual_rollout(helpers["models"](),changed_initial,actions,masks,8,helpers["analytic_provider"],provider_id,changed_payload["identity"]["state_receipt"]);changed_score=score_counterfactual_actions(changed_rollout,ids,[True]*8)
 checks={
  "one_receipt_bound_proposal_selected":scored["status"]=="proposal_selected" and set(scored["selected_proposal"])=={"candidate_id","action_receipt","terminal_branch_receipt"},
  "all_eight_candidates_scored":len(scored["candidates"])==8,
  "unsupported_selected_candidate_excluded":fallback["selected_proposal"] is not None and fallback["selected_proposal"]["candidate_id"]!=selected,
  "unsupported_reason_explicit":fallback["candidates"][ids.index(selected)]["abstention_reasons"]==["unsupported_action_capability"],
  "all_unsupported_abstains":all_denied["status"]=="abstain" and all_denied["selected_proposal"] is None,
  "strict_feasibility_abstains":strict["status"]=="abstain" and strict["selected_proposal"] is None,
  "goal_intervention_changes_scores":any(abs(scored["candidates"][i]["robust_score"]-changed_score["candidates"][i]["robust_score"])>1e-7 for i in range(8)),
  "member_values_retained":all(len(row["member_action_values"])==3 for row in scored["candidates"]),
  "uncertainty_retained_separately":all("epistemic_scale" in row and "aleatoric_scale" in row for row in scored["candidates"]),
  "constraint_and_feasibility_retained":all("minimum_member_feasibility" in row and "maximum_constraint_probability" in row for row in scored["candidates"]),
  "no_raw_actuator_values_returned":scored["raw_actuator_values_returned"] is False and scored["output_contract"]==["candidate_id","action_receipt","terminal_branch_receipt"],
  "no_execution_authority":scored["execution_authorized"] is False and scored["physical_execution_authorized"] is False,
 }
 tampered=copy.deepcopy(rollout);tampered["branch_receipts"][7][-1]=tampered["branch_receipts"][0][-1];checks["duplicate_branch_receipt_refused"]=refused(lambda:score_counterfactual_actions(tampered,ids,[True]*8))
 checks["duplicate_candidate_identity_refused"]=refused(lambda:score_counterfactual_actions(rollout,["same"]*8,[True]*8))
 checks["invalid_policy_refused"]=refused(lambda:score_counterfactual_actions(rollout,ids,[True]*8,ActionScoringPolicy(epistemic_penalty=-1.0)))
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round631.embodied-action-scoring-evidence.v1","status":"pass","seal_gate":7,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"candidates_scored":8,"selected_candidate":selected,"fallback_candidate":fallback["selected_proposal"]["candidate_id"],"proposal_fields":["candidate_id","action_receipt","terminal_branch_receipt"],"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_actuator_values_returned":False,"actual_training_executed":False,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
