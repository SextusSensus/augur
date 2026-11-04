from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id,sha256
from src.round688_residual_dynamics import normalize_actor_quaternions,task_utility
from src.round702_multistep_corrector import Round702MultistepCorrector
from src.round705_selective_shrinkage import shrinkage_features
def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round711-nested-domain-targets";m=json.loads((d/"manifest.json").read_text());v=json.loads((d/"verification.json").read_text())
 if v.get("status")!="passed" or not v.get("nested_training_authorized"):raise SystemExit("Round711 targets not verified")
 with np.load(d/"targets.npz",allow_pickle=False) as s:a={k:s[k].copy() for k in s.files}
 corrector=Round702MultistepCorrector(root);state=a["state"].astype(np.float32);mask=a["node_feature_mask"].astype(np.float32);edge=a["edge_features"].astype(np.float32);a1=a["action_first"].astype(np.float32);a2=a["action_second"].astype(np.float32);goal=a["task_geometry"].astype(np.float32);task=a["task_one_hot"].astype(np.float32);recursive=a["recursive_terminal"].astype(np.float32);members=[]
 with torch.inference_mode():
  for model,c in corrector.members:
   chunks=[]
   for start in range(0,len(state),512):
    sl=slice(start,min(start+512,len(state)));z=model(torch.from_numpy(((state[sl]-c["state_mean"].numpy())/c["state_scale"].numpy()).astype(np.float32)),torch.from_numpy(mask[sl]),torch.from_numpy(((edge[sl]-c["edge_mean"].numpy())/c["edge_scale"].numpy()).astype(np.float32)),torch.from_numpy(((a1[sl]-c["action_first_mean"].numpy())/c["action_first_scale"].numpy()).astype(np.float32)),torch.from_numpy(((a2[sl]-c["action_second_mean"].numpy())/c["action_second_scale"].numpy()).astype(np.float32)),torch.from_numpy(((goal[sl]-c["goal_mean"].numpy())/c["goal_scale"].numpy()).astype(np.float32)),torch.from_numpy(task[sl]));chunks.append(normalize_actor_quaternions(torch.from_numpy(recursive[sl])+z*c["residual_scale"].float()+c["residual_mean"].float()).numpy())
   members.append(np.concatenate(chunks))
 members=np.asarray(members,np.float32);corrected=members.mean(0);tasks=a["task_index"].astype(np.int64);corrected_utility=task_utility(torch.from_numpy(corrected),torch.from_numpy(state),torch.from_numpy(goal),torch.from_numpy(tasks)).numpy();disagreement=(members.std(0)*mask[None][0]).sum(-1)/np.maximum(mask.sum(-1),1);base=shrinkage_features(torch.from_numpy(task),torch.from_numpy(a1),torch.from_numpy(a2),torch.from_numpy(goal),torch.from_numpy(a["task_geometry_mask"].astype(np.float32)),torch.from_numpy(state),torch.from_numpy(mask),torch.from_numpy(recursive),torch.from_numpy(corrected),torch.from_numpy(a["recursive_utility"].astype(np.float32)),torch.from_numpy(corrected_utility)).numpy();features=np.concatenate([base,disagreement.astype(np.float32)],axis=1);out=root/"data/round711-frozen-correction-predictions";out.mkdir(parents=True,exist_ok=True);tp=out/"predictions.npz";np.savez_compressed(tp,corrected_members=members,corrected_mean=corrected,corrected_utility=corrected_utility,raw_features=features,domain_index=a["domain_index"],task_index=tasks);result={"schema":"worldmodel.round711.frozen-correction-predictions.v1","round":711,"status":"predictions_complete_gate_training_unopened","target_manifest_id":m["manifest_id"],"target_verification_evidence_id":v["evidence_id"],"correction_artifact_id":corrector.artifact_id,"sequence_count":len(state),"member_count":len(members),"feature_width":features.shape[1],"prior_evaluation_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"tensor_sha256":sha256(tp)};result["result_id"]=canonical_id(result);(out/"manifest.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()
