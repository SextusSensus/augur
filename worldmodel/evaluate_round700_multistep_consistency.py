from __future__ import annotations
import json
import sys
from pathlib import Path
import numpy as np
from materialize_round683_aggregated_features import new_raw_features
from materialize_round700_multistep_consistency_targets import raw_feature_set
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id,sha256
from src.round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder
from src.round700_multistep_corrector import Round700MultistepCorrector
from src.round702_multistep_corrector import Round702MultistepCorrector
from src.round705_selective_corrector import Round705SelectiveCorrector
from src.round707_fieldwise_corrector import Round707FieldwiseCorrector
from src.round709_pareto_corrector import Round709ParetoCorrector
def quaternion_error(predicted,truth):
 values=[]
 for row in (1,2,3):
  p=predicted[:,row,3:7];t=truth[:,row,3:7];p=p/np.maximum(np.linalg.norm(p,axis=1,keepdims=True),1e-12);t=t/np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12);values.append(1-np.minimum(np.abs(np.sum(p*t,axis=1)),1))
 return float(np.mean(np.stack(values,axis=1)))
def metrics(states,utilities,truth,true_utility,masks):
 expanded=np.broadcast_to(masks,truth.shape);return {"masked_terminal_state_mae":float(np.mean(np.abs(states-truth)[expanded])),"absolute_terminal_utility_error":float(np.mean(np.abs(utilities-true_utility))),"actor_quaternion_geodesic_error":quaternion_error(states,truth)}
def main()->None:
 variant=int(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1] in ("703","705","707","709") else 700;root=Path(__file__).resolve().parent;d=root/(f"data/round{variant}-disjoint-sequence-evaluation" if variant in (703,705,707,709) else "data/round700-disjoint-sequence-evaluation");manifest=json.loads((d/"manifest.json").read_text())
 if manifest.get("status")!="collection_complete_models_unopened":raise SystemExit("Round700 collection not sealed")
 with np.load(d/"evaluation-episodes.npz",allow_pickle=False) as s:data={k:s[k].copy() for k in s.files}
 raw=new_raw_features(root,data);builder=Round695ArbitratedFeatureBuilder(root);adapter=FrozenRound676EnsembleAdapter(root);corrector=Round709ParetoCorrector(root) if variant==709 else (Round707FieldwiseCorrector(root) if variant==707 else (Round705SelectiveCorrector(root) if variant==705 else (Round702MultistepCorrector(root) if variant==703 else Round700MultistepCorrector(root))));index={(int(data["task_index"][i]),int(data["episode_index"][i]),int(data["step_index"][i])):i for i in range(len(data["state"]))};records=[]
 for ti in range(3):
  for ei in range(12):
   for step in range(7):
    first=index[(ti,ei,step)];second=index[(ti,ei,step+1)];s1=int(data["exploration_index"][first]);s2=int(data["exploration_index"][second]);_,members,_,_=builder.transform(raw[first],data["node_feature_mask"][first]);predicted_first=members.mean(0)[s1].astype(np.float32);action1=data["candidate_actions"][first,s1].astype(np.float32);action2=data["candidate_actions"][second,s2].astype(np.float32);request=ComparisonRequest(predicted_first,data["node_feature_mask"][first],EDGE_INDEX.copy(),edge_features(predicted_first),str(data["task_id"][first]),0,action1,np.repeat(action2[None],8,axis=0),data["task_geometry"][first],data["task_geometry_mask"][first]);second_raw=raw_feature_set(adapter,request);_,terminal_members,terminal_utilities,_=builder.transform(second_raw,request.node_feature_mask);recursive=terminal_members.mean(0)[0].astype(np.float32);recursive_utility=float(terminal_utilities.mean(0)[0]);corrected,corrected_utilities=corrector.correct(data["state"][first],data["node_feature_mask"][first],data["edge_features"][first],action1,action2,data["task_geometry"][first],ti,recursive);truth=data["candidate_successor_states"][second,s2].astype(np.float32);true_utility=float(data["candidate_utilities"][second,s2]);records.append((ti,ei,step,data["node_feature_mask"][first],recursive,recursive_utility,corrected,corrected_utilities,truth,true_utility))
 task_index=np.asarray([r[0] for r in records]);masks=np.asarray([r[3] for r in records],bool);recursive=np.asarray([r[4] for r in records]);ru=np.asarray([r[5] for r in records]);corrected_members=np.asarray([r[6] for r in records]).transpose(1,0,2,3);corrected_utilities=np.asarray([r[7] for r in records]).transpose(1,0);truth=np.asarray([r[8] for r in records]);tu=np.asarray([r[9] for r in records]);systems={"recursive":(recursive,ru),"corrected":(corrected_members.mean(0),corrected_utilities.mean(0))};overall={k:metrics(s,u,truth,tu,masks) for k,(s,u) in systems.items()};per={};counts={};names=("masked_terminal_state_mae","absolute_terminal_utility_error","actor_quaternion_geodesic_error")
 for ti,task in enumerate(TASKS):
  selected=task_index==ti;per[task]={k:metrics(s[selected],u[selected],truth[selected],tu[selected],masks[selected]) for k,(s,u) in systems.items()};counts[task]=sum(per[task]["corrected"][name]<per[task]["recursive"][name] for name in names)
 gates={"overall_state_mae":overall["corrected"][names[0]]<overall["recursive"][names[0]],"overall_utility_error":overall["corrected"][names[1]]<overall["recursive"][names[1]],"overall_quaternion_error":overall["corrected"][names[2]]<overall["recursive"][names[2]],"each_task_improves_two_of_three":all(v>=2 for v in counts.values()),"finite":all(np.isfinite(v).all() for v in (recursive,ru,corrected_members,corrected_utilities,truth,tu))};pp=d/"evaluation-predictions.npz";np.savez_compressed(pp,task_index=task_index,node_feature_mask=masks,recursive_terminal=recursive,recursive_utility=ru,corrected_member_terminal=corrected_members,corrected_member_utility=corrected_utilities,true_terminal=truth,true_utility=tu);accepted=all(gates.values());metric_spec={700:"specs/round700_multistep_evaluation_metric_freeze.json",703:"specs/round703_multistep_evaluation_metric_freeze.json",705:"specs/round705_selective_evaluation_metric_freeze.json",707:"specs/round707_fieldwise_evaluation_metric_freeze.json",709:"specs/round709_pareto_evaluation_metric_freeze.json"}[variant];accepted_status={700:"accepted_for_round701_closed_loop",703:"accepted_for_round704_closed_loop",705:"accepted_for_round706_closed_loop",707:"accepted_for_round708_closed_loop",709:"accepted_for_round710_closed_loop"}[variant];result={"schema":f"worldmodel.round{variant}.multistep-consistency-evaluation-result.v1","round":variant,"status":accepted_status if accepted else "rejected_no_closed_loop","evaluation_manifest_id":manifest["manifest_id"],"metric_freeze_sha256":sha256(root/metric_spec),"training_result_id":corrector.artifact_id,"sequence_count":len(records),"overall":overall,"per_task":per,"task_improvement_counts":counts,"gates":{k:bool(v) for k,v in gates.items()},"gates_passed":sum(gates.values()),"gates_total":len(gates),"prediction_tensor_sha256":sha256(pp),"evaluation_data_used_for_training":False,"round684_access_count":0,"next_closed_loop_access_count":0,"hardware_dispatch_count":0};result["result_id"]=canonical_id(result);(d/"evaluation-result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()
