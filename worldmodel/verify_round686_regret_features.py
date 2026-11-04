from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round686-regret-sensitive-features";mp,tp=d/"manifest.json",d/"features.npz";m=json.loads(mp.read_text());
 with np.load(tp,allow_pickle=False) as s:a={k:s[k] for k in s.files}
 recomputed=((a["raw_features"].astype(np.float64)-a["feature_mean"])/a["feature_scale"]).astype(np.float32)
 checks={"schema_status":m.get("status")=="training_features_complete","identities":m.get("tensor_sha256")==sha256(tp) and m.get("manifest_id")==canonical_id({k:v for k,v in m.items() if k!="manifest_id"}),"shape":a["raw_features"].shape==a["normalized_features"].shape==(1440,8,477),"inventory":m.get("existing_training_state_count")==864 and m.get("new_round686_state_count")==576 and m.get("training_state_count")==1440,"training_only":set(a["role"].tolist())=={"train"},"source_inventory":{int(k):int(np.sum(a["source_round"]==k)) for k in np.unique(a["source_round"])}=={680:288,683:576,686:576},"normalization_inventory":m.get("normalization_fit_candidate_rows")==11520,"normalization_recomputed":bool(np.array_equal(recomputed,a["normalized_features"])),"finite":bool(np.isfinite(a["raw_features"]).all() and np.isfinite(a["normalized_features"]).all()),"labels":a["utility_target"].shape==a["success_target"].shape==(1440,8),"source_verified":m.get("round686_verification_evidence_id")=="PLACEHOLDER","rejected_evaluation_excluded":m.get("rejected_evaluation_data_used") is False,"future_seeds_unopened":m.get("round684_seeds_opened") is m.get("round687_seeds_opened") is False,"no_hardware":m.get("hardware_dispatch_count")==0};
 # Source evidence is read dynamically but remains identity-bound in the feature manifest.
 source=json.loads((root/"data/round686-regret-training-counterfactuals/verification.json").read_text());checks["source_verified"]=source.get("status")=="passed" and m.get("round686_verification_evidence_id")==source.get("evidence_id");checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.round686.regret-feature-verification.v1","round":686,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"manifest_id":m.get("manifest_id"),"tensor_sha256":m.get("tensor_sha256"),"rejected_or_future_data_used":False};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));
 if not all(checks.values()):raise SystemExit(1)
if __name__=="__main__":main()
