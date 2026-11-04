from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id, sha256

def main() -> None:
    root=Path(__file__).resolve().parent; directory=root/"data/round683-aggregated-decision-features"
    mp,tp=directory/"manifest.json",directory/"features.npz"; m=json.loads(mp.read_text(encoding="utf-8"))
    with np.load(tp,allow_pickle=False) as s: d={k:s[k] for k in s.files}
    train=d["role"]=="train"; new=d["source_round"]==683; old=d["source_round"]==680
    checks={
      "schema_status":m.get("status")=="features_materialized_without_training",
      "identities":m.get("tensor_sha256")==sha256(tp) and m.get("manifest_id")==canonical_id({k:v for k,v in m.items() if k!="manifest_id"}),
      "shape":d["raw_features"].shape==d["normalized_features"].shape==(1056,8,477),
      "inventory":int(old.sum())==288 and int(new.sum())==768 and int(train.sum())==864,
      "role_inventory":{r:int(np.sum(d["role"]==r)) for r in ("train","calibration","development_test")}=={"train":864,"calibration":96,"development_test":96},
      "finite":bool(np.isfinite(d["raw_features"]).all() and np.isfinite(d["normalized_features"]).all()),
      "normalization_train_only":m.get("normalization_fit_candidate_rows")==6912,
      "normalization_recomputed":bool(np.allclose(d["normalized_features"],((d["raw_features"].astype(np.float64)-d["feature_mean"])/d["feature_scale"]).astype(np.float32),rtol=1e-5,atol=1e-5)),
      "label_shapes":d["utility_target"].shape==d["success_target"].shape==(1056,8),
      "no_rejected_data":m.get("round682_data_used") is False,
      "fresh_unopened":m.get("round684_seeds_opened") is False,
      "source_verified":m.get("round683_verification_evidence_id")=="1d10b3511ff36d3a2bbc4238202decdd134360135469719694cef6a8e4bddfc9",
      "shared_feature_width":m.get("feature_width")==477,
      "no_hardware":m.get("hardware_dispatch_count")==0,
    }; checks={k:bool(v) for k,v in checks.items()}
    e={"schema":"worldmodel.round683.aggregated-feature-verification.v1","round":683,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"manifest_id":m["manifest_id"],"tensor_sha256":m["tensor_sha256"],"fresh_acceptance_seeds_opened":False}; e["evidence_id"]=canonical_id(e)
    (directory/"verification.json").write_text(json.dumps(e,indent=2)+"\n",encoding="utf-8"); print(json.dumps(e,indent=2))
    if not all(checks.values()): raise SystemExit(1)
if __name__=="__main__": main()
