from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_head import canonical_id,sha256
from src.round678_fresh_simulator_collector import NODE_MASK
def main()->None:
 root=Path(__file__).resolve().parent;old=root/"data/round688-residual-dynamics-targets";new=root/"data/round691-direct-planner-training-counterfactuals";om=json.loads((old/"manifest.json").read_text());nm=json.loads((new/"manifest.json").read_text());nv=json.loads((new/"verification.json").read_text())
 if nv.get("status")!="passed":raise SystemExit("Round 691 data is not verified")
 with np.load(old/"targets.npz",allow_pickle=False) as s:o={k:s[k].copy() for k in s.files}
 with np.load(new/"counterfactuals.npz",allow_pickle=False) as s:n={k:s[k].copy() for k in s.files}
 nr=new_raw_features(root,n);nf=nr[:,:,227:351].reshape(576,8,4,31).astype(np.float32);raw=np.concatenate([o["input_raw_features"],nr]);frozen=np.concatenate([o["frozen_successor_mean"],nf]);truth=np.concatenate([o["true_successor"],n["candidate_successor_states"]]);utility=np.concatenate([o["utility_target"],n["candidate_utilities"]]);tasks=np.concatenate([o["task_index"],n["task_index"]]).astype(np.int64);source=np.concatenate([o["source_round"],np.full(576,691)]).astype(np.int64);residual=(truth-frozen).astype(np.float32);ranges=utility.max(1)-utility.min(1);threshold=float(np.quantile(ranges,.75));arrays={"input_raw_features":raw.astype(np.float32),"frozen_successor_mean":frozen,"true_successor":truth.astype(np.float32),"residual_target":residual,"node_feature_mask":np.broadcast_to(NODE_MASK,(2016,4,31)),"utility_target":utility.astype(np.float32),"frozen_predicted_utility":raw[:,:,475].astype(np.float32),"task_index":tasks,"source_round":source,"high_utility_range_mask":ranges>=threshold};out=root/"data/round691-aggregated-dynamics-targets";out.mkdir(parents=True,exist_ok=True);tp=out/"targets.npz";np.savez_compressed(tp,**arrays);m={"schema":"worldmodel.round691.aggregated-dynamics-targets.v1","round":691,"status":"training_targets_complete","state_count":2016,"candidate_transition_count":16128,"existing_state_count":1440,"new_state_count":576,"high_utility_range_threshold":threshold,"old_manifest_id":om["manifest_id"],"new_manifest_id":nm["manifest_id"],"new_verification_evidence_id":nv["evidence_id"],"prior_evaluation_data_used":False,"round684_or_692_seeds_opened":False,"hardware_dispatch_count":0};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
