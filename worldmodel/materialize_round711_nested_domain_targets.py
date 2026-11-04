from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round700_multistep_consistency_targets import raw_feature_set
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id,sha256
from src.round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder
def main()->None:
 root=Path(__file__).resolve().parent;source_dir=root/"data/round711-aggregated-training-domains";manifest=json.loads((source_dir/"manifest.json").read_text());verification=json.loads((source_dir/"verification.json").read_text())
 if verification.get("status")!="passed" or not verification.get("nested_domain_training_authorized"):raise SystemExit("Round711 aggregate not verified")
 with np.load(source_dir/"action-pairs.npz",allow_pickle=False) as s:a={k:s[k].copy() for k in s.files}
 builder=Round695ArbitratedFeatureBuilder(root);adapter=FrozenRound676EnsembleAdapter(root);recursive=np.empty_like(a["true_terminal"]);recursive_utility=np.empty_like(a["true_utility"])
 for domain in range(6):
  for ti,task in enumerate(TASKS):
   for ei in range(12):
    state_rows=np.flatnonzero((a["domain_index"]==domain)&(a["task_index"]==ti)&(a["episode_index"]==ei));first_actions=np.asarray([a["action_first"][state_rows[a["first_action_index"][state_rows]==fi][0]] for fi in range(8)],np.float32);anchor=state_rows[0];first_request=ComparisonRequest(a["state"][anchor],a["node_feature_mask"][anchor],EDGE_INDEX.copy(),a["edge_features"][anchor],task,0,np.zeros(8,np.float32),first_actions,a["task_geometry"][anchor],a["task_geometry_mask"][anchor]);first_raw=raw_feature_set(adapter,first_request);_,first_members,_,_=builder.transform(first_raw,first_request.node_feature_mask);predicted_first=first_members.mean(0)
    for fi in range(8):
     rows=state_rows[a["first_action_index"][state_rows]==fi];rows=rows[np.argsort(a["second_action_index"][rows])];second_request=ComparisonRequest(predicted_first[fi],a["node_feature_mask"][anchor],EDGE_INDEX.copy(),edge_features(predicted_first[fi]),task,0,first_actions[fi],a["action_second"][rows],a["task_geometry"][anchor],a["task_geometry_mask"][anchor]);second_raw=raw_feature_set(adapter,second_request);_,members,utilities,_=builder.transform(second_raw,second_request.node_feature_mask);recursive[rows]=members.mean(0);recursive_utility[rows]=utilities.mean(0)
 arrays={"state":a["state"],"node_feature_mask":a["node_feature_mask"],"edge_features":a["edge_features"],"action_first":a["action_first"],"action_second":a["action_second"],"task_geometry":a["task_geometry"],"task_geometry_mask":a["task_geometry_mask"],"task_index":a["task_index"],"task_one_hot":a["task_one_hot"],"domain_index":a["domain_index"],"episode_index":a["episode_index"],"episode_seed":a["episode_seed"],"first_action_index":a["first_action_index"],"second_action_index":a["second_action_index"],"recursive_terminal":recursive.astype(np.float32),"true_terminal":a["true_terminal"],"residual_target":(a["true_terminal"]-recursive).astype(np.float32),"recursive_utility":recursive_utility,"true_utility":a["true_utility"]};out=root/"data/round711-nested-domain-targets";out.mkdir(parents=True,exist_ok=True);tp=out/"targets.npz";np.savez_compressed(tp,**arrays);m={"schema":"worldmodel.round711.nested-domain-targets.v1","round":711,"status":"targets_complete_training_unopened","source_manifest_id":manifest["manifest_id"],"source_verification_evidence_id":verification["evidence_id"],"base_model_artifact_id":builder.artifact_id,"domain_count":6,"sequence_count":len(a["state"]),"prior_evaluation_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round711_nested_domain_safe_correction_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
