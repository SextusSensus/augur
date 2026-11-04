from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_features import FEATURE_GROUPS,feature_slices
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent; old=root/"data/round683-aggregated-decision-features"; new=root/"data/round686-regret-training-counterfactuals"; om=json.loads((old/"manifest.json").read_text()); nm=json.loads((new/"manifest.json").read_text()); nv=json.loads((new/"verification.json").read_text())
 if nv.get("status")!="passed" or nm.get("tensor_sha256")!=sha256(new/"counterfactuals.npz"):raise SystemExit("Round 686 data not verified")
 with np.load(old/"features.npz",allow_pickle=False) as s:o={k:s[k].copy() for k in s.files}
 with np.load(new/"counterfactuals.npz",allow_pickle=False) as s:n={k:s[k].copy() for k in s.files}
 old_train=o["role"]=="train"; raw=np.concatenate([o["raw_features"][old_train],new_raw_features(root,n)]); utilities=np.concatenate([o["utility_target"][old_train],n["candidate_utilities"]]); successes=np.concatenate([o["success_target"][old_train],n["candidate_successes"]]); tasks=np.concatenate([o["task_index"][old_train],n["task_index"]]).astype(np.int64); roles=np.full(len(raw),"train",dtype="U32"); source_round=np.concatenate([o["source_round"][old_train],np.full(len(n["state"]),686)]).astype(np.int64); width=sum(FEATURE_GROUPS.values()); fit=raw.reshape(-1,width).astype(np.float64); mean,scale=fit.mean(0),fit.std(0); constant=scale<1e-8;scale[constant]=1; normalized=((raw.astype(np.float64)-mean)/scale).astype(np.float32); arrays={"raw_features":raw,"normalized_features":normalized,"feature_mean":mean,"feature_scale":scale,"constant_feature_mask":constant,"utility_target":utilities.astype(np.float32),"success_target":successes.astype(np.bool_),"role":roles,"task_index":tasks,"source_round":source_round}; out=root/"data/round686-regret-sensitive-features";out.mkdir(parents=True,exist_ok=True);tp=out/"features.npz";np.savez_compressed(tp,**arrays);m={"schema":"worldmodel.round686.regret-sensitive-features.v1","round":686,"status":"training_features_complete","state_count":len(raw),"candidate_count":8,"feature_width":width,"existing_training_state_count":int(old_train.sum()),"new_round686_state_count":len(n["state"]),"training_state_count":len(raw),"normalization_fit_candidate_rows":len(raw)*8,"feature_groups":FEATURE_GROUPS,"feature_slices":feature_slices(),"old_feature_manifest_id":om["manifest_id"],"round686_source_manifest_id":nm["manifest_id"],"round686_verification_evidence_id":nv["evidence_id"],"rejected_evaluation_data_used":False,"round684_seeds_opened":False,"round687_seeds_opened":False,"hardware_dispatch_count":0};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
