from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_training import _train_one
from src.variable_scene_reasoning_contract import canonical
GATE6=ROOT/"data/round-667-fresh-physical-decision-preregistration-evidence.json";PREREG=ROOT/"data/round-667-fresh-physical-decision-preregistration.json";PRIOR=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json";TRAIN=ROOT/"data/round667-typed/train_transitions.npz";POLICY=ROOT/"specs/round667_gate7_training_execution_authorization_policy.json";SOURCE=ROOT/"src/fresh_physical_decision_training.py";GATE6_ID="312c31dd65f76611102874828d81169264f4c31966ba32f2c7578d13e7b34b50";POLICY_SHA="f4eb2554bcd0976385a340287192a5b73a6f5a1d010b60ebd14bb3795bb0211d";SOURCE_SHA="fd7e5344c39192ebc8cf2a9cdb6a00a7a1dca12448806dc9ab2e3db7876abf71"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 inputs=(GATE6,PREREG,PRIOR,TRAIN,POLICY,SOURCE);before={str(p):sha(p) for p in inputs};g=json.loads(GATE6.read_text());p=json.loads(POLICY.read_text());q=json.loads(PREREG.read_text());prior=json.loads(PRIOR.read_text());text=SOURCE.read_text();tree=ast.parse(text);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate6_preregistration_evidence_is_exact",g["evidence_identity"]==p["gate6_evidence_identity"]==GATE6_ID)
 check("frozen_execution_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("training_source_is_exact",sha(SOURCE)==p["training_source_sha256"]==SOURCE_SHA)
 check("source_is_valid_python",isinstance(tree,ast.Module))
 check("four_model_order_is_frozen",p["models"]==["bounded_gated_hybrid","ungated_hybrid","learned_only","state_only"])
 check("fixed_optimizer_budget_is_exact",p["steps_per_model"]==q["training"]["steps_per_model"]==1200 and p["total_optimizer_steps"]==q["training"]["total_optimizer_steps"]==4800)
 check("optimizer_step_has_immediate_counter_increment","optimizer.step()\n  steps+=1" in text)
 check("optimizer_step_is_outside_first_loss_condition","if first is None:\n   first=float(loss.detach())\n  optimizer.zero_grad" in text)
 check("per_model_runtime_counter_is_asserted","steps!=settings[\"steps_per_model\"]" in text)
 check("aggregate_runtime_counter_is_asserted","actual_steps!=settings[\"total_optimizer_steps\"]" in text)
 check("checkpoint_finalization_precedes_dataset_calibration",text.index("finalized=all")<text.index("with np.load(dataset_path"))
 check("deterministic_replay_is_required",p["deterministic_replay_required"] and q["training"]["byte_identical_replay_required"])
 check("retry_and_selection_are_forbidden",p["retry_count"]==0 and q["training"]["retry_count"]==0 and not q["training"]["validation_selection"])
 with np.load(TRAIN,allow_pickle=False) as train:
  state=np.asarray(train["state"],np.float64).reshape(192,64,13);action=np.asarray(train["action"],np.float64).reshape(192,64,3);nxt=np.asarray(train["next_continuous_state"],np.float64).reshape(192,64,12);contact=np.asarray(train["next_contact"],np.float64).reshape(192,64)
 states=np.empty((192,65,13));states[:,:64]=state;states[:,64,:12]=nxt[:,63];states[:,64,12]=contact[:,63];mean=nxt[:,:,:9].reshape(-1,9).mean(0);std=np.maximum(nxt[:,:,:9].reshape(-1,9).std(0),1e-8);settings=dict(q["training"]);settings["steps_per_model"]=2;settings["batch_windows"]=4;smoke=[]
 for kind in p["models"]:
  _,metrics=_train_one(kind,q["models"][kind]["seed"],states,action,prior,mean,std,settings);smoke.append(metrics["optimizer_steps_completed"])
 check("executable_smoke_counts_every_optimizer_step",smoke==[2,2,2,2])
 boundary=p["claim_boundary"];check("all_targets_outcomes_training_and_authority_remain_closed",all(not value for value in boundary.values()))
 check("inputs_are_immutable",before=={str(x):sha(x) for x in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.training-execution-authorization-evidence.v1","round":667,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate6_evidence_identity":GATE6_ID,"policy_sha256":POLICY_SHA,"training_source_sha256":SOURCE_SHA,"total_optimizer_steps":4800,"training_executed":False,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-training-execution-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
