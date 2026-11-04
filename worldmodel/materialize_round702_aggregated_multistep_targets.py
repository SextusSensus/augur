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
 root=Path(__file__).resolve().parent;old_dir=root/"data/round700-multistep-consistency-targets";new_dir=root/"data/round702-counterfactual-action-pairs";om=json.loads((old_dir/"manifest.json").read_text());ov=json.loads((old_dir/"verification.json").read_text());nm=json.loads((new_dir/"manifest.json").read_text());nv=json.loads((new_dir/"verification.json").read_text())
 if ov.get("status")!="passed" or nv.get("status")!="passed" or not nv.get("aggregation_authorized"):raise SystemExit("Round702 sources not verified")
 with np.load(old_dir/"targets.npz",allow_pickle=False) as s:old={k:s[k].copy() for k in s.files}
 with np.load(new_dir/"action-pairs.npz",allow_pickle=False) as s:new={k:s[k].copy() for k in s.files}
 builder=Round695ArbitratedFeatureBuilder(root);adapter=FrozenRound676EnsembleAdapter(root);recursive=np.empty_like(new["true_terminal"]);recursive_utility=np.empty_like(new["true_utility"])
 for ti,task in enumerate(TASKS):
  for ei in range(12):
   state_rows=np.flatnonzero((new["task_index"]==ti)&(new["episode_index"]==ei));first_actions=np.asarray([new["action_first"][state_rows[new["first_action_index"][state_rows]==fi][0]] for fi in range(8)],np.float32);anchor=state_rows[0];first_request=ComparisonRequest(new["state"][anchor],new["node_feature_mask"][anchor],EDGE_INDEX.copy(),new["edge_features"][anchor],task,0,np.zeros(8,np.float32),first_actions,new["task_geometry"][anchor],new["task_geometry_mask"][anchor]);first_raw=raw_feature_set(adapter,first_request);_,first_members,_,_=builder.transform(first_raw,first_request.node_feature_mask);predicted_first=first_members.mean(0)
   for fi in range(8):
    rows=state_rows[new["first_action_index"][state_rows]==fi];rows=rows[np.argsort(new["second_action_index"][rows])];second_request=ComparisonRequest(predicted_first[fi],new["node_feature_mask"][anchor],EDGE_INDEX.copy(),edge_features(predicted_first[fi]),task,0,first_actions[fi],new["action_second"][rows],new["task_geometry"][anchor],new["task_geometry_mask"][anchor]);second_raw=raw_feature_set(adapter,second_request);_,members,utilities,_=builder.transform(second_raw,second_request.node_feature_mask);recursive[rows]=members.mean(0);recursive_utility[rows]=utilities.mean(0)
 new_arrays={"state":new["state"],"node_feature_mask":new["node_feature_mask"],"edge_features":new["edge_features"],"action_first":new["action_first"],"action_second":new["action_second"],"task_geometry":new["task_geometry"],"task_geometry_mask":new["task_geometry_mask"],"task_index":new["task_index"],"task_one_hot":new["task_one_hot"],"recursive_terminal":recursive.astype(np.float32),"true_terminal":new["true_terminal"],"residual_target":(new["true_terminal"]-recursive).astype(np.float32),"recursive_utility":recursive_utility,"true_utility":new["true_utility"]};common=tuple(new_arrays);arrays={key:np.concatenate([old[key],new_arrays[key]]) for key in common};arrays["source_round"]=np.concatenate([np.full(504,700,np.int64),np.full(2304,702,np.int64)]);out=root/"data/round702-aggregated-multistep-targets";out.mkdir(parents=True,exist_ok=True);tp=out/"targets.npz";np.savez_compressed(tp,**arrays);m={"schema":"worldmodel.round702.aggregated-multistep-targets.v1","round":702,"status":"training_targets_complete","old_manifest_id":om["manifest_id"],"old_verification_evidence_id":ov["evidence_id"],"new_manifest_id":nm["manifest_id"],"new_verification_evidence_id":nv["evidence_id"],"base_model_artifact_id":builder.artifact_id,"selected_sequence_count":504,"counterfactual_sequence_count":2304,"sequence_count":len(arrays["state"]),"prior_evaluation_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round702_counterfactual_action_pair_collection_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
