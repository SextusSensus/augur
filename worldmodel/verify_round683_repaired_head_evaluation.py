from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import SharedDecisionValueHead,canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent; fd=root/"data/round683-aggregated-decision-features"; td=root/"build-round683-repaired-head-training"; ed=root/"build-round683-repaired-head-evaluation"; result=json.loads((ed/"development-test-result.json").read_text(encoding="utf-8")); calibration=json.loads((ed/"calibration.json").read_text(encoding="utf-8")); training=json.loads((td/"training-result.json").read_text(encoding="utf-8")); tv=json.loads((td/"training-verification.json").read_text(encoding="utf-8")); manifest=json.loads((fd/"manifest.json").read_text(encoding="utf-8")); tp=fd/"features.npz"
 with np.load(tp,allow_pickle=False) as s: x=torch.from_numpy(s["normalized_features"].copy()); targets=s["utility_target"].copy(); roles=s["role"].copy(); tasks=s["task_index"].copy(); source=s["source_round"].copy()
 members=[]
 for row in training["runs"]:
  c=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False); model=SharedDecisionValueHead(); model.load_state_dict(c["model_state_dict"],strict=True); model.eval(); means=c["utility_mean"].numpy(); scales=c["utility_scale"].numpy()
  with torch.inference_mode(): p=np.asarray([[float(model(x[i:i+1,j:j+1,:]).item()) for j in range(8)] for i in range(len(x))])
  members.append(p*scales[tasks,None]+means[tasks,None])
 pred=np.asarray(members,dtype=np.float64); mean=pred.mean(0); std=pred.std(0); cal=(roles=="calibration")&(source==683); test=(roles=="development_test")&(source==683); temp=float(np.clip(np.sqrt(np.mean((targets[cal]-mean[cal])**2/(std[cal]**2+1e-6))),0.1,100)); selected=np.argmax(mean[test]-0.25*temp*std[test],axis=1); truth=targets[test].astype(np.float64); chosen=truth[np.arange(len(truth)),selected]; regret=truth.max(1)-chosen; advantage=chosen-truth.mean(1); tt=tasks[test]; per={}
 for task in range(3):
  mask=tt==task; per[str(task)]={"state_count":int(mask.sum()),"epsilon_optimal_rate":float(np.mean(regret[mask]<=.005)),"mean_oracle_regret":float(np.mean(regret[mask])),"mean_selected_true_advantage":float(np.mean(advantage[mask])),"distinct_selected_action_count":len(set(selected[mask].tolist()))}
 close=lambda a,b: abs(a-b)<=1e-12
 checks={"schema_status":result.get("schema")=="worldmodel.round683.repaired-head-development-test-result.v1" and result.get("status")=="rejected","result_identity":result.get("result_id")==canonical_id({k:v for k,v in result.items() if k!="result_id"}),"training_bound":result.get("training_result_id")==training["result_id"] and result.get("training_verification_evidence_id")==tv["evidence_id"],"feature_bound":manifest.get("tensor_sha256")==sha256(tp),"calibration_identity":calibration.get("calibration_id")==canonical_id({k:v for k,v in calibration.items() if k!="calibration_id"}),"calibration_recomputed":close(calibration["temperature"],temp),"test_inventory":result.get("development_test_state_count")==int(test.sum())==96,"epsilon_recomputed":close(result["epsilon_optimal_rate"],float(np.mean(regret<=.005))),"regret_recomputed":close(result["mean_oracle_regret"],float(np.mean(regret))) and close(result["maximum_oracle_regret"],float(np.max(regret))),"advantage_recomputed":close(result["mean_selected_true_advantage"],float(np.mean(advantage))),"per_task_recomputed":result.get("per_task")==per,"gates_rejected":result.get("gates_passed")==4 and result.get("gates_total")==7 and not all(result.get("gates",{}).values()),"permutation_exact":result.get("maximum_permutation_error")==0.0,"rejected_and_fresh_unopened":result.get("round682_access_count")==result.get("round684_access_count")==0,"no_hardware":result.get("hardware_dispatch_count")==0}; checks={k:bool(v) for k,v in checks.items()}
 e={"schema":"worldmodel.round683.repaired-head-evaluation-verification.v1","round":683,"status":"passed_verified_rejection" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"evaluation_result_id":result["result_id"],"g4_permission":"denied","round684_seeds_must_remain_unopened":True}; e["evidence_id"]=canonical_id(e); (ed/"development-test-verification.json").write_text(json.dumps(e,indent=2)+"\n",encoding="utf-8"); print(json.dumps(e,indent=2));
 if not all(checks.values()): raise SystemExit(1)
if __name__=="__main__": main()
