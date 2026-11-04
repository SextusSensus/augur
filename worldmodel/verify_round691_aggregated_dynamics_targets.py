from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
from src.round678_fresh_simulator_collector import NODE_MASK
def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round691-aggregated-dynamics-targets";m=json.loads((d/"manifest.json").read_text());tp=d/"targets.npz";
 with np.load(tp,allow_pickle=False) as s:a={k:s[k] for k in s.files}
 residual=a["true_successor"]-a["frozen_successor_mean"];checks={"schema_status":m.get("status")=="training_targets_complete","identities":m.get("tensor_sha256")==sha256(tp) and m.get("manifest_id")==canonical_id({k:v for k,v in m.items() if k!="manifest_id"}),"inventory":a["input_raw_features"].shape==(2016,8,477) and a["true_successor"].shape==(2016,8,4,31) and m.get("candidate_transition_count")==16128,"source_counts":{int(k):int(np.sum(a["source_round"]==k)) for k in np.unique(a["source_round"])}=={680:288,683:576,686:576,691:576},"residual_exact":bool(np.array_equal(a["residual_target"],residual.astype(np.float32))),"mask":bool(np.array_equal(a["node_feature_mask"],np.broadcast_to(NODE_MASK,(2016,4,31)))),"finite":all(np.isfinite(a[k]).all() for k in ("input_raw_features","true_successor","residual_target","utility_target")),"high_range":int(a["high_utility_range_mask"].sum())>=504,"source_verified":m.get("new_verification_evidence_id")=="DYNAMIC","firewall":m.get("prior_evaluation_data_used") is m.get("round684_or_692_seeds_opened") is False,"no_hardware":m.get("hardware_dispatch_count")==0};source=json.loads((root/"data/round691-direct-planner-training-counterfactuals/verification.json").read_text());checks["source_verified"]=source.get("status")=="passed" and m.get("new_verification_evidence_id")==source.get("evidence_id");checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.round691.aggregated-dynamics-target-verification.v1","round":691,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"manifest_id":m["manifest_id"],"tensor_sha256":m["tensor_sha256"],"evaluation_seeds_opened":False};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));
 if not all(checks.values()):raise SystemExit(1)
if __name__=="__main__":main()
