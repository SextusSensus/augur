from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from evaluate_round700_multistep_consistency import metrics
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id,sha256
from src.round688_residual_dynamics import normalize_actor_quaternions,task_utility
from src.round705_selective_shrinkage import apply_fieldwise_shrinkage
from src.round711_domain_safety import DomainSafetyGate
NAMES=("masked_terminal_state_mae","absolute_terminal_utility_error","actor_quaternion_geodesic_error")
GRID=np.round(np.arange(.1,1.,.05),2)
def evaluate(a,domain,states,utilities):
 ix=a["domain_index"]==domain;rec=a["recursive_terminal"][ix];ru=a["recursive_utility"][ix];truth=a["true_terminal"][ix];tu=a["true_utility"][ix];mask=a["node_feature_mask"][ix];tasks=a["task_index"][ix];overall={"recursive":metrics(rec,ru,truth,tu,mask),"corrected":metrics(states,utilities,truth,tu,mask)};per={};counts={}
 for ti,name in enumerate(TASKS):
  selected=tasks==ti;per[name]={"recursive":metrics(rec[selected],ru[selected],truth[selected],tu[selected],mask[selected]),"corrected":metrics(states[selected],utilities[selected],truth[selected],tu[selected],mask[selected])};counts[name]=int(sum(per[name]["corrected"][metric]<per[name]["recursive"][metric] for metric in NAMES))
 gates={"overall_state_mae":overall["corrected"][NAMES[0]]<overall["recursive"][NAMES[0]],"overall_utility_error":overall["corrected"][NAMES[1]]<overall["recursive"][NAMES[1]],"overall_quaternion_error":overall["corrected"][NAMES[2]]<overall["recursive"][NAMES[2]],"each_task_improves_two_of_three":all(v>=2 for v in counts.values()),"finite":np.isfinite(states).all() and np.isfinite(utilities).all()};relative=[(overall["recursive"][name]-overall["corrected"][name])/max(overall["recursive"][name],1e-12) for name in NAMES];return overall,per,counts,{k:bool(v) for k,v in gates.items()},relative
def main()->None:
 root=Path(__file__).resolve().parent;build=root/"build-round711-leave-domain-out-safety";source=json.loads((build/"training-result.json").read_text());verification=json.loads((build/"training-verification.json").read_text());target_dir=root/"data/round711-nested-domain-targets";prediction_dir=root/"data/round711-frozen-correction-predictions"
 if verification.get("status")!="passed":raise SystemExit("Round711 result not verified")
 with np.load(target_dir/"targets.npz",allow_pickle=False) as s:a={k:s[k].copy() for k in s.files}
 with np.load(prediction_dir/"predictions.npz",allow_pickle=False) as s:p={k:s[k].copy() for k in s.files}
 domain_predictions={}
 for domain in range(6):
  ix=a["domain_index"]==domain;cp=torch.load(build/f"held-domain-{domain}.pt",map_location="cpu",weights_only=False);model=DomainSafetyGate();model.load_state_dict(cp["model_state_dict"]);model.eval();X=torch.from_numpy(((p["raw_features"][ix]-cp["feature_mean"].numpy())/cp["feature_scale"].numpy()).astype(np.float32));recursive=torch.from_numpy(a["recursive_terminal"][ix].astype(np.float32));corrected=torch.from_numpy(p["corrected_mean"][ix].astype(np.float32))
  with torch.inference_mode():strength,accept=model(X);field=apply_fieldwise_shrinkage(recursive,corrected,strength)
  domain_predictions[domain]=(recursive,field,accept,torch.from_numpy(a["state"][ix].astype(np.float32)),torch.from_numpy(a["task_geometry"][ix].astype(np.float32)),torch.from_numpy(a["task_index"][ix].astype(np.int64)))
 results=[]
 for held in range(6):
  feasible=[]
  for threshold in GRID:
   domain_rows=[];valid=True
   for domain in range(6):
    if domain==held:continue
    recursive,field,accept,state,goal,tasks=domain_predictions[domain];fused=normalize_actor_quaternions(torch.where((accept>=threshold)[:,None,None],field,recursive));utilities=task_utility(fused,state,goal,tasks).numpy();overall,per,counts,gates,relative=evaluate(a,domain,fused.numpy(),utilities);valid &= all(gates.values());domain_rows.append({"domain":domain,"relative":relative,"gates":gates})
   if valid:feasible.append((min(value for row in domain_rows for value in row["relative"]),float(threshold),domain_rows))
  if feasible:chosen=max(feasible,key=lambda row:(row[0],row[1]));threshold=chosen[1];selection_worst=chosen[0]
  else:threshold=1.0;selection_worst=0.0
  recursive,field,accept,state,goal,tasks=domain_predictions[held];fused=normalize_actor_quaternions(torch.where((accept>=threshold)[:,None,None],field,recursive));utilities=task_utility(fused,state,goal,tasks).numpy();overall,per,counts,gates,relative=evaluate(a,held,fused.numpy(),utilities);results.append({"held_domain":held,"selected_threshold":threshold,"feasible_threshold_count":len(feasible),"selection_worst_relative_improvement":selection_worst,"overall":overall,"per_task":per,"task_improvement_counts":counts,"gates":gates,"gates_passed":int(sum(gates.values())),"gates_total":len(gates),"fallback_rate":float(np.mean(accept.numpy()<threshold))})
 all_pass=all(row["gates_passed"]==row["gates_total"] for row in results);result={"schema":"worldmodel.round712.nested-fallback-threshold-result.v1","round":712,"status":"nested_threshold_validation_passed" if all_pass else "nested_threshold_validation_rejected","preregistration_sha256":sha256(root/"specs/round712_nested_fallback_threshold_preregistration.json"),"source_training_result_id":source["result_id"],"source_verification_evidence_id":verification["evidence_id"],"threshold_grid":[float(v) for v in GRID],"outer_results":results,"all_outer_domains_passed":all_pass,"fresh_evaluation_authorized":False,"evaluation_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0};result["result_id"]=canonical_id(result);out=root/"build-round712-nested-fallback-thresholds";out.mkdir(parents=True,exist_ok=True);(out/"calibration-result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps({"status":result["status"],"outer_results":[{"domain":r["held_domain"],"threshold":r["selected_threshold"],"feasible":r["feasible_threshold_count"],"gates":f'{r["gates_passed"]}/{r["gates_total"]}',"counts":r["task_improvement_counts"]} for r in results],"result_id":result["result_id"]},indent=2))
if __name__=="__main__":main()
