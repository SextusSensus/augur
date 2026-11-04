from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
from src.round678_fresh_simulator_collector import NODE_MASK
def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round688-residual-dynamics-targets";mp,tp=d/"manifest.json",d/"targets.npz";m=json.loads(mp.read_text());
 with np.load(tp,allow_pickle=False) as s:a={k:s[k] for k in s.files}
 mask=np.broadcast_to(NODE_MASK,(1440,8,4,31));res=a["true_successor"]-a["frozen_successor_mean"];selected=np.argmax(a["frozen_predicted_utility"],1);regret=a["utility_target"].max(1)-a["utility_target"][np.arange(1440),selected]
 checks={"schema_status":m.get("status")=="training_targets_complete","identities":m.get("tensor_sha256")==sha256(tp) and m.get("manifest_id")==canonical_id({k:v for k,v in m.items() if k!="manifest_id"}),"inventory":a["input_raw_features"].shape==(1440,8,477) and a["true_successor"].shape==(1440,8,4,31),"residual_exact":bool(np.array_equal(a["residual_target"],res.astype(np.float32))),"mask_exact":bool(np.array_equal(a["node_feature_mask"],np.broadcast_to(NODE_MASK,(1440,4,31)))),"finite":all(np.isfinite(a[k]).all() for k in ("input_raw_features","true_successor","residual_target","utility_target")),"state_mae":abs(m["baseline_masked_state_mae"]-float(np.mean(np.abs(res[mask]))))<=1e-15,"baseline_rate":abs(m["baseline_epsilon_optimal_rate"]-float(np.mean(regret<=.005)))<=1e-15,"baseline_regret":abs(m["baseline_mean_oracle_regret"]-float(np.mean(regret)))<=1e-15,"source_rounds":{int(k):int(np.sum(a["source_round"]==k)) for k in np.unique(a["source_round"])}=={680:288,683:576,686:576},"high_range_count":int(a["high_utility_range_mask"].sum())>=360,"firewall":m.get("rejected_evaluation_data_used") is m.get("round684_or_688_evaluation_seeds_opened") is False,"no_hardware":m.get("hardware_dispatch_count")==0};checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.round688.residual-target-verification.v1","round":688,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"manifest_id":m["manifest_id"],"tensor_sha256":m["tensor_sha256"],"evaluation_seeds_opened":False};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));
 if not all(checks.values()):raise SystemExit(1)
if __name__=="__main__":main()
