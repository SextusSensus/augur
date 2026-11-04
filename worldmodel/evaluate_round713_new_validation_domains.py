from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from evaluate_round700_multistep_consistency import metrics
from materialize_round700_multistep_consistency_targets import raw_feature_set
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id,sha256
from src.round688_residual_dynamics import normalize_actor_quaternions,task_utility
from src.round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder
from src.round702_multistep_corrector import Round702MultistepCorrector
from src.round705_selective_shrinkage import shrinkage_features
from src.round711_domain_safety import FieldDomainSafetyGate,apply_field_safe_correction
NAMES=("masked_terminal_state_mae","absolute_terminal_utility_error","actor_quaternion_geodesic_error")
def gate_metrics(task_index,masks,recursive,ru,candidate,cu,truth,tu):
 systems={"recursive":(recursive,ru),"corrected":(candidate,cu)};overall={k:metrics(s,u,truth,tu,masks) for k,(s,u) in systems.items()};per={};counts={}
 for ti,name in enumerate(TASKS):
  ix=task_index==ti;per[name]={k:metrics(s[ix],u[ix],truth[ix],tu[ix],masks[ix]) for k,(s,u) in systems.items()};counts[name]=int(sum(per[name]["corrected"][metric]<per[name]["recursive"][metric] for metric in NAMES))
 gates={"overall_state_mae":overall["corrected"][NAMES[0]]<overall["recursive"][NAMES[0]],"overall_utility_error":overall["corrected"][NAMES[1]]<overall["recursive"][NAMES[1]],"overall_quaternion_error":overall["corrected"][NAMES[2]]<overall["recursive"][NAMES[2]],"each_task_improves_two_of_three":all(value>=2 for value in counts.values()),"finite":all(np.isfinite(x).all() for x in (candidate,cu))};return overall,per,counts,{k:bool(v) for k,v in gates.items()}
def main()->None:
 root=Path(__file__).resolve().parent;training=json.loads((root/"build-round713-fieldwise-fallback-training/training-result.json").read_text());verification=json.loads((root/"build-round713-fieldwise-fallback-training/training-verification.json").read_text())
 if verification.get("status")!="passed" or not verification.get("validation_open_authorized"):raise SystemExit("Round713 validation open not authorized")
 arrays=[];bindings=[]
 for domain in (6,7,8):
  d=root/f"data/round713-validation-domain-{domain}";m=json.loads((d/"manifest.json").read_text());v=json.loads((d/"verification.json").read_text())
  if v.get("status")!="passed" or not v.get("validation_open_authorized"):raise SystemExit(f"validation domain {domain} not verified")
  with np.load(d/"action-pairs.npz",allow_pickle=False) as s:arrays.append({k:s[k].copy() for k in s.files})
  bindings.append({"domain_index":domain,"manifest_id":m["manifest_id"],"verification_evidence_id":v["evidence_id"],"tensor_sha256":m["tensor_sha256"]})
 a={k:np.concatenate([x[k] for x in arrays]) for k in arrays[0]};builder=Round695ArbitratedFeatureBuilder(root);adapter=FrozenRound676EnsembleAdapter(root);recursive=np.empty_like(a["true_terminal"]);recursive_utility=np.empty_like(a["true_utility"])
 for domain in (6,7,8):
  for ti,task in enumerate(TASKS):
   for ei in range(12):
    state_rows=np.flatnonzero((a["domain_index"]==domain)&(a["task_index"]==ti)&(a["episode_index"]==ei));first_actions=np.asarray([a["action_first"][state_rows[a["first_action_index"][state_rows]==fi][0]] for fi in range(8)],np.float32);anchor=state_rows[0];request=ComparisonRequest(a["state"][anchor],a["node_feature_mask"][anchor],EDGE_INDEX.copy(),a["edge_features"][anchor],task,0,np.zeros(8,np.float32),first_actions,a["task_geometry"][anchor],a["task_geometry_mask"][anchor]);raw=raw_feature_set(adapter,request);_,first_members,_,_=builder.transform(raw,request.node_feature_mask);predicted_first=first_members.mean(0)
    for fi in range(8):
     rows=state_rows[a["first_action_index"][state_rows]==fi];rows=rows[np.argsort(a["second_action_index"][rows])];request=ComparisonRequest(predicted_first[fi],a["node_feature_mask"][anchor],EDGE_INDEX.copy(),edge_features(predicted_first[fi]),task,0,first_actions[fi],a["action_second"][rows],a["task_geometry"][anchor],a["task_geometry_mask"][anchor]);raw=raw_feature_set(adapter,request);_,members,utilities,_=builder.transform(raw,request.node_feature_mask);recursive[rows]=members.mean(0);recursive_utility[rows]=utilities.mean(0)
 corrector=Round702MultistepCorrector(root);state=a["state"].astype(np.float32);mask=a["node_feature_mask"].astype(np.float32);edge=a["edge_features"].astype(np.float32);a1=a["action_first"].astype(np.float32);a2=a["action_second"].astype(np.float32);goal=a["task_geometry"].astype(np.float32);task_one=a["task_one_hot"].astype(np.float32);members=[]
 with torch.inference_mode():
  for model,c in corrector.members:
   chunks=[]
   for start in range(0,len(state),512):
    sl=slice(start,min(start+512,len(state)));z=model(torch.from_numpy(((state[sl]-c["state_mean"].numpy())/c["state_scale"].numpy()).astype(np.float32)),torch.from_numpy(mask[sl]),torch.from_numpy(((edge[sl]-c["edge_mean"].numpy())/c["edge_scale"].numpy()).astype(np.float32)),torch.from_numpy(((a1[sl]-c["action_first_mean"].numpy())/c["action_first_scale"].numpy()).astype(np.float32)),torch.from_numpy(((a2[sl]-c["action_second_mean"].numpy())/c["action_second_scale"].numpy()).astype(np.float32)),torch.from_numpy(((goal[sl]-c["goal_mean"].numpy())/c["goal_scale"].numpy()).astype(np.float32)),torch.from_numpy(task_one[sl]));chunks.append(normalize_actor_quaternions(torch.from_numpy(recursive[sl].astype(np.float32))+z*c["residual_scale"].float()+c["residual_mean"].float()).numpy())
   members.append(np.concatenate(chunks))
 correction_members=np.asarray(members,np.float32);corrected=correction_members.mean(0);tasks=a["task_index"].astype(np.int64);corrected_utility=task_utility(torch.from_numpy(corrected),torch.from_numpy(state),torch.from_numpy(goal),torch.from_numpy(tasks)).numpy();disagreement=(correction_members.std(0)*mask).sum(-1)/np.maximum(mask.sum(-1),1);base=shrinkage_features(torch.from_numpy(task_one),torch.from_numpy(a1),torch.from_numpy(a2),torch.from_numpy(goal),torch.from_numpy(a["task_geometry_mask"].astype(np.float32)),torch.from_numpy(state),torch.from_numpy(mask),torch.from_numpy(recursive.astype(np.float32)),torch.from_numpy(corrected),torch.from_numpy(recursive_utility.astype(np.float32)),torch.from_numpy(corrected_utility)).numpy();features=np.concatenate([base,disagreement.astype(np.float32)],axis=1);candidate_members=[];candidate_utilities=[];acceptances=[]
 with torch.inference_mode():
  for run in training["runs"]:
   cp=torch.load(root/run["checkpoint_path"],map_location="cpu",weights_only=False);model=FieldDomainSafetyGate();model.load_state_dict(cp["model_state_dict"]);model.eval();strength,accept=model(torch.from_numpy(((features-cp["feature_mean"].numpy())/cp["feature_scale"].numpy()).astype(np.float32)));fused=normalize_actor_quaternions(apply_field_safe_correction(torch.from_numpy(recursive.astype(np.float32)),torch.from_numpy(corrected),strength,accept,cp["hard_fallback_threshold"],hard=True));candidate_members.append(fused.numpy());candidate_utilities.append(task_utility(fused,torch.from_numpy(state),torch.from_numpy(goal),torch.from_numpy(tasks)).numpy());acceptances.append(accept.numpy())
 candidate_members=np.asarray(candidate_members);candidate_utilities=np.asarray(candidate_utilities);candidate=candidate_members.mean(0);cu=candidate_utilities.mean(0);overall,per,counts,gates=gate_metrics(tasks,a["node_feature_mask"],recursive,recursive_utility,candidate,cu,a["true_terminal"],a["true_utility"]);domains={}
 for domain in (6,7,8):
  ix=a["domain_index"]==domain;o,pd,c,g=gate_metrics(tasks[ix],a["node_feature_mask"][ix],recursive[ix],recursive_utility[ix],candidate[ix],cu[ix],a["true_terminal"][ix],a["true_utility"][ix]);domains[str(domain)]={"overall":o,"per_task":pd,"task_improvement_counts":c,"gates":g,"gates_passed":sum(g.values()),"gates_total":len(g)}
 accepted=all(gates.values()) and all(row["gates_passed"]==row["gates_total"] for row in domains.values());out=root/"data/round713-new-domain-validation";out.mkdir(parents=True,exist_ok=True);pp=out/"predictions.npz";np.savez_compressed(pp,domain_index=a["domain_index"],task_index=tasks,node_feature_mask=a["node_feature_mask"],recursive_terminal=recursive,recursive_utility=recursive_utility,candidate_members=candidate_members,candidate_member_utilities=candidate_utilities,acceptances=np.asarray(acceptances),true_terminal=a["true_terminal"],true_utility=a["true_utility"]);result={"schema":"worldmodel.round713.new-domain-validation-result.v1","round":713,"status":"accepted_for_round714_closed_loop" if accepted else "rejected_no_closed_loop","training_result_id":training["result_id"],"training_verification_evidence_id":verification["evidence_id"],"metric_freeze_sha256":sha256(root/"specs/round713_new_domain_validation_metric_freeze.json"),"domain_bindings":bindings,"sequence_count":len(state),"overall":overall,"per_task":per,"task_improvement_counts":counts,"gates":gates,"gates_passed":sum(gates.values()),"gates_total":len(gates),"per_domain":domains,"prediction_sha256":sha256(pp),"validation_data_used_for_training":False,"round684_access_count":0,"hardware_dispatch_count":0};result["result_id"]=canonical_id(result);(out/"evaluation-result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()
