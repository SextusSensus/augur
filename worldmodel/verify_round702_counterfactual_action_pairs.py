from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from src.round678_task_utility import prospective_task_utility
from src.round679_closed_loop_decision import local_candidate_actions
from src.round680_decision_head import canonical_id,sha256
def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round702-counterfactual-action-pairs";m=json.loads((d/"manifest.json").read_text());tp=d/"action-pairs.npz"
 with np.load(tp,allow_pickle=False) as s:a={k:s[k].copy() for k in s.files}
 training=root/"data/round678-development-training/training-tensors.npz";actions_exact=True;utility_exact=True;edge_exact=True;inventory=set()
 for ti,task in enumerate(TASKS):
  for ei in range(12):
   state_rows=np.flatnonzero((a["task_index"]==ti)&(a["episode_index"]==ei));first_expected=local_candidate_actions(training,ti,np.zeros(8,np.float32),0)
   for fi in range(8):
    rows=state_rows[a["first_action_index"][state_rows]==fi];rows=rows[np.argsort(a["second_action_index"][rows])];second_expected=local_candidate_actions(training,ti,first_expected[fi],1);actions_exact &= len(rows)==8 and np.all(a["action_first"][rows]==first_expected[fi]) and np.array_equal(a["action_second"][rows],second_expected);request=ComparisonRequest(a["state"][rows[0]],a["node_feature_mask"][rows[0]],EDGE_INDEX.copy(),a["edge_features"][rows[0]],task,0,np.zeros(8,np.float32),a["action_second"][rows],a["task_geometry"][rows[0]],a["task_geometry_mask"][rows[0]]);utilities=prospective_task_utility(a["true_terminal"][rows][None],request)[0];utility_exact &= np.allclose(utilities,a["true_utility"][rows],rtol=0,atol=1e-6);edge_exact &= np.array_equal(a["edge_features"][rows[0]],edge_features(a["state"][rows[0]]));inventory.update((ti,ei,fi,int(si)) for si in a["second_action_index"][rows])
 expected={(ti,ei,fi,si) for ti in range(3) for ei in range(12) for fi in range(8) for si in range(8)};seeds=set(map(int,np.unique(a["episode_seed"])));expected_seeds={*range(702500,702512),*range(712500,712512),*range(722500,722512)};checks={"manifest_identity":m.get("manifest_id")==canonical_id({k:v for k,v in m.items() if k!="manifest_id"}),"tensor_identity":m.get("tensor_sha256")==sha256(tp),"preregistration_binding":m.get("preregistration_sha256")==sha256(root/"specs/round702_counterfactual_action_pair_collection_preregistration.json"),"inventory":m.get("initial_state_count")==36 and m.get("first_branch_count")==288 and m.get("action_pair_count")==len(a["state"])==2304 and inventory==expected,"seed_inventory":seeds==expected_seeds,"shapes":a["state"].shape==a["first_successor"].shape==a["true_terminal"].shape==(2304,4,31) and a["action_first"].shape==a["action_second"].shape==(2304,8),"action_generation_exact":actions_exact,"edge_generation_exact":edge_exact,"utility_recomputed":utility_exact,"replay_exact":m.get("maximum_reset_error")==m.get("maximum_first_successor_replay_error")==0,"finite":all(np.isfinite(v).all() for v in a.values()),"branch_first_successor_consistent":all(np.max(np.ptp(a["first_successor"][(a["task_index"]==ti)&(a["episode_index"]==ei)&(a["first_action_index"]==fi)],axis=0))==0 for ti in range(3) for ei in range(12) for fi in range(8)),"firewall":m.get("prior_evaluation_data_used") is False and m.get("round684_seeds_opened") is False,"no_hardware":m.get("hardware_dispatch_count")==0};checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.round702.counterfactual-action-pair-verification.v1","round":702,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"manifest_id":m["manifest_id"],"aggregation_authorized":all(checks.values()),"round684_seeds_opened":False,"hardware_dispatch_count":0};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));
 if not all(checks.values()):raise SystemExit(1)
if __name__=="__main__":main()
