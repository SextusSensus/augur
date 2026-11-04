from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import SharedDecisionValueHead,canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent; fd=root/"data/round683-aggregated-decision-features"; td=root/"build-round683-repaired-head-training"; out=root/"build-round683-repaired-head-evaluation"; out.mkdir(parents=True,exist_ok=True)
 m=json.loads((fd/"manifest.json").read_text(encoding="utf-8")); fv=json.loads((fd/"verification.json").read_text(encoding="utf-8")); tr=json.loads((td/"training-result.json").read_text(encoding="utf-8")); tv=json.loads((td/"training-verification.json").read_text(encoding="utf-8")); tp=fd/"features.npz"
 if fv.get("status")!="passed" or tv.get("status")!="passed" or m.get("tensor_sha256")!=sha256(tp): raise SystemExit("verified prerequisites differ")
 with np.load(tp,allow_pickle=False) as s: features=s["normalized_features"].copy(); targets=s["utility_target"].copy(); roles=s["role"].copy(); tasks=s["task_index"].copy(); source_round=s["source_round"].copy()
 x=torch.from_numpy(features); members=[]; permutation=[]; reverse=np.arange(7,-1,-1)
 for row in tr["runs"]:
  c=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False); model=SharedDecisionValueHead(); model.load_state_dict(c["model_state_dict"],strict=True); model.eval(); means=c["utility_mean"].numpy(); scales=c["utility_scale"].numpy()
  with torch.inference_mode():
   p=np.asarray([[float(model(x[i:i+1,j:j+1,:]).item()) for j in range(8)] for i in range(len(x))])
   pr=np.asarray([[float(model(x[i:i+1,j:j+1,:]).item()) for j in reverse] for i in range(len(x))])
  permutation.append(float(np.max(np.abs(pr-p[:,reverse])))); members.append(p*scales[tasks,None]+means[tasks,None])
 predictions=np.asarray(members,dtype=np.float64); mean=predictions.mean(axis=0); std=predictions.std(axis=0); cal=(roles=="calibration")&(source_round==683); test=(roles=="development_test")&(source_round==683)
 residual=targets[cal]-mean[cal]; temperature=float(np.clip(np.sqrt(np.mean(residual**2/(std[cal]**2+1e-6))),0.1,100.0)); calibration={"schema":"worldmodel.round683.repaired-head-calibration.v1","round":683,"status":"calibration_complete_development_test_unopened","training_result_id":tr["result_id"],"calibration_state_count":int(cal.sum()),"temperature":temperature,"robust_penalty":0.25,"development_test_access_count":0,"round684_access_count":0}; calibration["calibration_id"]=canonical_id(calibration); (out/"calibration.json").write_text(json.dumps(calibration,indent=2)+"\n",encoding="utf-8")
 robust=mean[test]-0.25*temperature*std[test]; selected=np.argmax(robust,axis=1); truth=targets[test].astype(np.float64); chosen=truth[np.arange(len(truth)),selected]; regret=truth.max(axis=1)-chosen; advantage=chosen-truth.mean(axis=1); test_tasks=tasks[test]; per_task={}
 for task in range(3):
  mask=test_tasks==task; per_task[str(task)]={"state_count":int(mask.sum()),"epsilon_optimal_rate":float(np.mean(regret[mask]<=0.005)),"mean_oracle_regret":float(np.mean(regret[mask])),"mean_selected_true_advantage":float(np.mean(advantage[mask])),"distinct_selected_action_count":len(set(selected[mask].tolist()))}
 gates={"epsilon_optimal_rate_at_least_0_95":float(np.mean(regret<=0.005))>=0.95,"mean_selected_true_advantage_positive":float(np.mean(advantage))>0,"each_task_advantage_nonnegative":all(v["mean_selected_true_advantage"]>=0 for v in per_task.values()),"per_task_mean_regret_at_most_0_005":all(v["mean_oracle_regret"]<=0.005 for v in per_task.values()),"all_tasks_nonconstant":all(v["distinct_selected_action_count"]>1 for v in per_task.values()),"finite_outputs":bool(np.isfinite(predictions).all() and np.isfinite(robust).all()),"candidate_permutation_consistent":max(permutation)<=1e-6}; gates={k:bool(v) for k,v in gates.items()}
 result={"schema":"worldmodel.round683.repaired-head-development-test-result.v1","round":683,"status":"accepted" if all(gates.values()) else "rejected","training_result_id":tr["result_id"],"training_verification_evidence_id":tv["evidence_id"],"calibration_id":calibration["calibration_id"],"development_test_state_count":int(test.sum()),"development_test_access_count":1,"epsilon_optimal_rate":float(np.mean(regret<=0.005)),"mean_oracle_regret":float(np.mean(regret)),"maximum_oracle_regret":float(np.max(regret)),"mean_selected_true_advantage":float(np.mean(advantage)),"per_task":per_task,"uncertainty_temperature":temperature,"maximum_permutation_error":max(permutation),"gates":gates,"gates_passed":sum(gates.values()),"gates_total":len(gates),"round682_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0,"claim_boundary":"development-test only; passing permits but does not satisfy fresh G4"}; result["result_id"]=canonical_id(result); (out/"development-test-result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8"); print(json.dumps(result,indent=2))
if __name__=="__main__": main()
