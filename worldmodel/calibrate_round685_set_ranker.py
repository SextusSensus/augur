from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id,sha256
from src.round685_set_ranker import SharedCandidateSetRanker

def main()->None:
 root=Path(__file__).resolve().parent; fd=root/"data/round683-aggregated-decision-features"; td=root/"build-round685-set-ranker-training"; out=root/"build-round685-set-ranker-evaluation"; out.mkdir(parents=True,exist_ok=True); m=json.loads((fd/"manifest.json").read_text()); tr=json.loads((td/"training-result.json").read_text()); tv=json.loads((td/"training-verification.json").read_text()); tp=fd/"features.npz"
 if tv.get("status")!="passed" or m.get("tensor_sha256")!=sha256(tp): raise SystemExit("verified prerequisite differs")
 with np.load(tp,allow_pickle=False) as s: x=torch.from_numpy(s["normalized_features"].copy()); y=s["utility_target"].copy(); roles=s["role"].copy(); tasks=s["task_index"].copy(); source=s["source_round"].copy()
 mask=(roles=="calibration")&(source==683); members=[]
 for row in tr["runs"]:
  c=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False); model=SharedCandidateSetRanker(); model.load_state_dict(c["model_state_dict"],strict=True); model.eval(); means=c["utility_mean"].numpy(); scales=c["utility_scale"].numpy()
  with torch.inference_mode(): p=np.asarray([model.forward_exact(x[i:i+1]).numpy() for i in np.flatnonzero(mask)])
  members.append(p*scales[tasks[mask],None]+means[tasks[mask],None])
 pred=np.asarray(members,dtype=np.float64); mean=pred.mean(0); std=pred.std(0); temperature=float(np.clip(np.sqrt(np.mean((y[mask]-mean)**2/(std**2+1e-6))),.1,100)); result={"schema":"worldmodel.round685.set-ranker-calibration.v1","round":685,"status":"calibration_frozen_new_development_unopened","training_result_id":tr["result_id"],"training_verification_evidence_id":tv["evidence_id"],"calibration_state_count":int(mask.sum()),"ensemble_standard_deviation_temperature":temperature,"robust_penalty":0.25,"round683_development_test_access_count":0,"round685_development_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0}; result["calibration_id"]=canonical_id(result); (out/"calibration.json").write_text(json.dumps(result,indent=2)+"\n"); print(json.dumps(result,indent=2))
if __name__=="__main__":main()
