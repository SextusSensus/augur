from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from materialize_round683_aggregated_features import new_raw_features
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id,sha256
from src.round688_residual_dynamics import ResidualSuccessorModel,normalize_actor_quaternions
def main()->None:
 root=Path(__file__).resolve().parent;dd=root/"data/round688-disjoint-dynamics-evaluation";td=root/"build-round688-residual-dynamics-training";m=json.loads((dd/"manifest.json").read_text());tr=json.loads((td/"training-result.json").read_text());tv=json.loads((td/"training-verification.json").read_text());tp=dd/"evaluation-transitions.npz"
 if tv.get("status")!="passed" or m.get("tensor_sha256")!=sha256(tp):raise SystemExit("verified prerequisites differ")
 with np.load(tp,allow_pickle=False) as s:d={k:s[k].copy() for k in s.files}
 raw=new_raw_features(root,d);frozen=raw[:,:,227:351].reshape(-1,8,4,31).astype(np.float32);truth=d["candidate_successor_states"].astype(np.float32);members=[];permutation_errors=[]
 for row in tr["runs"]:
  c=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False);model=ResidualSuccessorModel();model.load_state_dict(c["model_state_dict"],strict=True);model.eval();mean=c["input_mean"].numpy();scale=c["input_scale"].numpy();rm=c["residual_mean"].numpy();rs=c["residual_scale"].numpy();candidate=[]
  with torch.inference_mode():
   for state in range(len(raw)):
    rows=[]
    for candidate_index in range(8):
     x=torch.from_numpy(((raw[state,candidate_index].astype(np.float64)-mean)/scale).astype(np.float32))[None,:];z=model(x).numpy()[0];corrected=torch.from_numpy(frozen[state,candidate_index]+(z*rs+rm).reshape(4,31))[None,:,:];rows.append(normalize_actor_quaternions(corrected).numpy()[0])
    candidate.append(rows)
    reverse_rows=[]
    for candidate_index in range(7,-1,-1):
     x=torch.from_numpy(((raw[state,candidate_index].astype(np.float64)-mean)/scale).astype(np.float32))[None,:];z=model(x).numpy()[0];corrected=torch.from_numpy(frozen[state,candidate_index]+(z*rs+rm).reshape(4,31))[None,:,:];reverse_rows.append(normalize_actor_quaternions(corrected).numpy()[0])
    permutation_errors.append(float(np.max(np.abs(np.asarray(reverse_rows)[::-1]-np.asarray(rows)))))
  members.append(candidate)
 corrected_members=np.asarray(members,dtype=np.float32);corrected=corrected_members.mean(0);mask=np.broadcast_to(d["node_feature_mask"][:,None,:,:],truth.shape);frozen_mae=float(np.mean(np.abs(frozen-truth)[mask]));corrected_mae=float(np.mean(np.abs(corrected-truth)[mask]));true_u=d["candidate_utilities"].astype(np.float64);frozen_u=np.empty_like(true_u);corrected_member_u=np.empty((3,len(raw),8),dtype=np.float64)
 for i in range(len(raw)):
  request=ComparisonRequest(d["state"][i],d["node_feature_mask"][i],d["edge_index"][i],d["edge_features"][i],str(d["task_id"][i]),0,d["previous_action"][i],d["candidate_actions"][i],d["task_geometry"][i],d["task_geometry_mask"][i]);frozen_u[i]=prospective_task_utility(frozen[i][None,...],request)[0];corrected_member_u[:,i]=prospective_task_utility(corrected_members[:,i],request)
 corrected_u=corrected_member_u.mean(0)
 def metrics(scores:np.ndarray,rows:np.ndarray)->dict:
  selected=np.argmax(scores,1);regret=rows.max(1)-rows[np.arange(len(rows)),selected];return {"epsilon_optimal_rate":float(np.mean(regret<=.005)),"mean_oracle_regret":float(np.mean(regret)),"maximum_oracle_regret":float(np.max(regret))}
 overall={"frozen":{"masked_state_mae":frozen_mae,**metrics(frozen_u,true_u)},"corrected":{"masked_state_mae":corrected_mae,**metrics(corrected_u,true_u)}};per={}
 for ti,task in enumerate(TASKS):
  ix=d["task_index"]==ti;per[task]={"frozen":{"masked_state_mae":float(np.mean(np.abs(frozen[ix]-truth[ix])[mask[ix]])),**metrics(frozen_u[ix],true_u[ix])},"corrected":{"masked_state_mae":float(np.mean(np.abs(corrected[ix]-truth[ix])[mask[ix]])),**metrics(corrected_u[ix],true_u[ix])}}
 improvements={task:sum(per[task]["corrected"][k]<per[task]["frozen"][k] if k!="epsilon_optimal_rate" else per[task]["corrected"][k]>per[task]["frozen"][k] for k in ("masked_state_mae","epsilon_optimal_rate","mean_oracle_regret")) for task in TASKS};maximum_permutation_error=max(permutation_errors);gates={"state_mae_improved":corrected_mae<frozen_mae,"epsilon_rate_improved":overall["corrected"]["epsilon_optimal_rate"]>overall["frozen"]["epsilon_optimal_rate"],"mean_regret_improved":overall["corrected"]["mean_oracle_regret"]<overall["frozen"]["mean_oracle_regret"],"each_task_two_of_three":all(v>=2 for v in improvements.values()),"finite":bool(np.isfinite(corrected_members).all() and np.isfinite(corrected_member_u).all()),"permutation_consistent":maximum_permutation_error<=1e-6};gates={k:bool(v) for k,v in gates.items()};prediction_path=dd/"evaluation-predictions.npz";np.savez_compressed(prediction_path,frozen_successor=frozen,corrected_member_successor=corrected_members,true_successor=truth,frozen_utility=frozen_u,corrected_member_utility=corrected_member_u,true_utility=true_u,task_index=d["task_index"],node_feature_mask=d["node_feature_mask"]);r={"schema":"worldmodel.round688.residual-dynamics-evaluation.v1","round":688,"status":"accepted_for_decision_integration" if all(gates.values()) else "rejected","evaluation_manifest_id":m["manifest_id"],"training_result_id":tr["result_id"],"training_verification_evidence_id":tv["evidence_id"],"prediction_tensor_sha256":sha256(prediction_path),"state_count":len(raw),"candidate_transition_count":len(raw)*8,"overall":overall,"per_task":per,"task_improvement_counts":improvements,"maximum_permutation_error":maximum_permutation_error,"gates":gates,"gates_passed":sum(gates.values()),"gates_total":len(gates),"evaluation_data_used_for_training":False,"round684_access_count":0,"hardware_dispatch_count":0};r["result_id"]=canonical_id(r);(dd/"evaluation-result.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
if __name__=="__main__":main()
