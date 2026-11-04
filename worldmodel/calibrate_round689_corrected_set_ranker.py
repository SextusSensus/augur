from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id
from src.round685_set_ranker import SharedCandidateSetRanker
from src.round689_corrected_feature_builder import CorrectedFeatureBuilder
def main()->None:
 root=Path(__file__).resolve().parent;old=root/"data/round683-aggregated-decision-features";fd=root/"data/round689-corrected-decision-features";td=root/"build-round689-corrected-set-ranker-training";out=root/"build-round689-corrected-set-ranker-evaluation";out.mkdir(parents=True,exist_ok=True);tr=json.loads((td/"training-result.json").read_text());tv=json.loads((td/"training-verification.json").read_text())
 if tv.get("status")!="passed":raise SystemExit("training not verified")
 with np.load(old/"features.npz",allow_pickle=False) as s:raw=s["raw_features"].copy();y=s["utility_target"].copy();roles=s["role"].copy();tasks=s["task_index"].copy();source=s["source_round"].copy()
 with np.load(fd/"features.npz",allow_pickle=False) as s:mean=s["feature_mean"].copy();scale=s["feature_scale"].copy()
 mask=(roles=="calibration")&(source==683);builder=CorrectedFeatureBuilder(root);corrected=np.asarray([builder.transform(raw[i])[0] for i in np.flatnonzero(mask)]);x=torch.from_numpy(((corrected.astype(np.float64)-mean)/scale).astype(np.float32));members=[]
 for row in tr["runs"]:
  c=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False);m=SharedCandidateSetRanker();m.load_state_dict(c["model_state_dict"],strict=True);m.eval();means=c["utility_mean"].numpy();scales=c["utility_scale"].numpy()
  with torch.inference_mode():p=np.asarray([m.forward_exact(x[i:i+1]).numpy() for i in range(len(x))])
  members.append(p*scales[tasks[mask],None]+means[tasks[mask],None])
 pred=np.asarray(members,dtype=np.float64);pm=pred.mean(0);ps=pred.std(0);temperature=float(np.clip(np.sqrt(np.mean((y[mask]-pm)**2/(ps**2+1e-6))),.1,100));r={"schema":"worldmodel.round689.corrected-set-ranker-calibration.v1","round":689,"status":"calibration_frozen_development_and_round684_unopened","training_result_id":tr["result_id"],"training_verification_evidence_id":tv["evidence_id"],"residual_dynamics_artifact_id":builder.artifact_id,"calibration_source":"authorized Round 683 calibration role with corrected live feature stack","calibration_state_count":int(mask.sum()),"temperature":temperature,"robust_penalty":.25,"rejected_evaluation_access_count":0,"round689_development_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0};r["calibration_id"]=canonical_id(r);(out/"calibration.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
if __name__=="__main__":main()
