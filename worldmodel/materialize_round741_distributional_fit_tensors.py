from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round727_recurrent_dynamics_tensors import request_at
from run_round740_catastrophic_tail_diagnostic import native_predictions
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent;s=root/"data/round741-expanded-fit-corpus";out=root/"data/round741-distributional-fit-tensors";out.mkdir(exist_ok=True);sm=json.loads((s/"manifest.json").read_text());sv=json.loads((s/"verification.json").read_text());parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text());path=s/"counterfactuals.npz"
 if sv.get("status")!="passed" or not sv.get("fit_tensorization_authorized") or sha256(path)!=sm.get("tensor_sha256"):raise SystemExit("Round741 fit tensorization is not authorized")
 with np.load(path,allow_pickle=False) as z:x={k:z[k].copy() for k in z.files}
 lookup={(int(x["episode_seed"][i]),int(x["step_index"][i])):i for i in range(512)};h=np.zeros((512,8,204),np.float32);lengths=x["step_index"]+1;q=np.zeros((512,8,20),np.float32);base=np.zeros((512,8,124),np.float32);adapter=FrozenRound676EnsembleAdapter(root)
 for i in range(512):
  for step in range(int(lengths[i])):
   j=lookup[(int(x["episode_seed"][i]),step)];h[i,step]=np.concatenate([x["state"][j].reshape(-1),x["edge_features"][j].reshape(-1),x["previous_action"][j]])
  geometry=np.concatenate([x["task_geometry"][i],x["task_geometry_mask"][i].astype(np.float32)]);q[i]=np.concatenate([x["candidate_actions"][i],np.broadcast_to(geometry,(8,12))],axis=1);base[i]=adapter.predict_members(request_at(x,i)).mean(0).reshape(8,124)
 target=x["candidate_successor_states"].reshape(512,8,124).astype(np.float32);mask=np.broadcast_to(x["node_feature_mask"][:,None].reshape(512,1,124),target.shape).copy();temporary={"history":h,"history_length":lengths,"query":q,"base_successor":base,"target_successor":target,"target_mask":mask};member,_,_,successors=native_predictions(root,temporary,parent["runs"]);candidate=np.concatenate([member.transpose(1,2,0),member.mean(0)[...,None],member.std(0)[...,None],q,successors.mean(0),successors.std(0)],axis=2).astype(np.float32);utility=x["candidate_utilities"].astype(np.float32);regret=utility.max(1)[:,None]-utility;catastrophic=(regret>.1).astype(np.float32);tensor=out/"fit.npz";np.savez_compressed(tensor,history=h,history_length=lengths,candidate_features=candidate,target_utility=utility,target_regret=regret.astype(np.float32),target_catastrophic=catastrophic,episode_seed=x["episode_seed"],step_index=x["step_index"],seed_block=x["seed_block"])
 m={"schema":"worldmodel.round741.distributional-fit-tensors.v1","round":741,"status":"complete_pending_independent_verification","source_manifest_id":sm["manifest_id"],"source_verification_evidence_id":sv["evidence_id"],"parent_training_result_id":parent["result_id"],"fit_artifact_sha256":sha256(tensor),"state_count":512,"candidate_feature_width":273,"epsilon_tail_candidate_count":int((regret>.01).sum()),"catastrophic_candidate_count":int((regret>.1).sum()),"accessed_roles":["fit"],"label_fields_in_inputs":[],"evaluation_collected":False,"outer_collected":False,"preregistration_sha256":sha256(root/"specs/round741_distributional_tail_regret_preregistration.json"),"round684_seeds_opened":False,"hardware_dispatch_count":0};m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
