from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent; s=root/"data/round739-fresh-evaluation-corpus"; o=root/"data/round739-calibration-tensors"; o.mkdir(exist_ok=True); sv=json.loads((root/"build-round739-bounded-retention/selection-verification.json").read_text()); cv=json.loads((s/"verification.json").read_text()); sm=json.loads((s/"manifest.json").read_text())
 if sv.get("status")!="passed" or not sv.get("calibration_materialization_authorized") or cv.get("status")!="passed":raise SystemExit("Round739 calibration tensorization is not authorized")
 with np.load(s/"counterfactuals.npz",allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
 ix=np.flatnonzero(data["seed_block"]==1); lookup={(int(data["episode_seed"][i]),int(data["step_index"][i])):i for i in range(256)}; h=np.zeros((128,8,204),np.float32); lengths=data["step_index"][ix]+1; q=np.zeros((128,8,20),np.float32); base=np.zeros((128,8,124),np.float32); adapter=FrozenRound676EnsembleAdapter(root)
 for local,i in enumerate(ix):
  for step in range(int(lengths[local])):
   j=lookup[(int(data["episode_seed"][i]),step)]; h[local,step]=np.concatenate([data["state"][j].reshape(-1),data["edge_features"][j].reshape(-1),data["previous_action"][j]])
  geometry=np.concatenate([data["task_geometry"][i],data["task_geometry_mask"][i].astype(np.float32)]); q[local]=np.concatenate([data["candidate_actions"][i],np.broadcast_to(geometry,(8,12))],axis=1); base[local]=adapter.predict_members(request_at(data,int(i))).mean(0).reshape(8,124)
 target=data["candidate_successor_states"][ix].reshape(128,8,124); mask=np.broadcast_to(data["node_feature_mask"][ix,None].reshape(128,1,124),target.shape).copy(); path=o/"calibration.npz"; np.savez_compressed(path,history=h,history_length=lengths,query=q,base_successor=base,target_successor=target,target_mask=mask,target_utility=data["candidate_utilities"][ix],target_success=data["candidate_successes"][ix],episode_seed=data["episode_seed"][ix],step_index=data["step_index"][ix],seed_block=data["seed_block"][ix],original_index=ix)
 m={"schema":"worldmodel.round739.calibration-tensors.v1","round":739,"status":"complete_pending_independent_verification","source_manifest_id":sm["manifest_id"],"source_verification_evidence_id":cv["evidence_id"],"selection_verification_evidence_id":sv["evidence_id"],"calibration_artifact_sha256":sha256(path),"state_count":128,"accessed_roles":["calibration"],"outer_collected":False,"round684_seeds_opened":False,"hardware_dispatch_count":0}; m["manifest_id"]=canonical_id(m); (o/"manifest.json").write_text(json.dumps(m,indent=2)+"\n"); print(json.dumps(m,indent=2))
if __name__=="__main__":main()
