from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_typed_transitions import _write
from src.train_only_decision_feasibility import _candidate_sequences
from src.variable_scene_reasoning_contract import canonical
GATE4_ID="cdc204378acd85223ef830baf5e29a81907d4cd018c2ec7e550345542f37d364"
class FeasibleRobustDecisionTensorError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionTensorError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def role_ids(policy,name):first,last=policy["local_episode_ranges"][name];return np.arange(first,last,dtype=np.int64)
def windows(states,actions,ids,seeds,max_horizon):
 count_per=actions.shape[1]-max_horizon+1;count=len(ids)*count_per;initial=np.empty((count,13),np.float64);sequence=np.empty((count,max_horizon,3),np.float64);episode_seed=np.empty(count,np.int64);step_id=np.empty(count,np.int64);cursor=0
 for episode in ids:
  stop=cursor+count_per;initial[cursor:stop]=states[episode,:count_per];sequence[cursor:stop]=np.stack([actions[episode,index:index+max_horizon] for index in range(count_per)]);episode_seed[cursor:stop]=seeds[episode];step_id[cursor:stop]=np.arange(count_per);cursor=stop
 return {"initial_state":initial,"action_sequence":sequence,"episode_seed":episode_seed,"step_id":step_id}
def target_commitment(states,ids,horizons,count_per):
 continuous=[];contact=[]
 for horizon in horizons:
  for episode in ids:continuous.append(states[episode,horizon:horizon+count_per,:12]);contact.append(states[episode,horizon:horizon+count_per,12].astype(np.uint8))
 return hashlib.sha256(np.concatenate(continuous).astype("<f8").tobytes()+np.concatenate(contact).astype(np.uint8).tobytes()).hexdigest()
def decision_inputs(states,actions,seeds,ids,prefix):
 candidate=np.empty((len(ids),16,80,3),np.float64)
 for row,episode in enumerate(ids):
  state=states[episode,prefix];candidate[row]=_candidate_sequences(state[9:12]-state[3:6],80)
 return {"decision_state":states[ids,prefix].copy(),"replay_prefix":actions[ids,:prefix].copy(),"candidate_action_sequences":candidate,"episode_seed":seeds[ids].copy()}
def materialize(gate4_path:Path,dataset_manifest_path:Path,policy_path:Path,dataset_path:Path,output_dir:Path,output_path:Path)->dict[str,Any]:
 gate4=load(gate4_path);dataset_manifest=load(dataset_manifest_path);policy=load(policy_path)
 if gate4.get("evidence_identity")!=GATE4_ID or gate4.get("status")!="pass" or not valid(gate4):raise FeasibleRobustDecisionTensorError("Gate 4 differs")
 if dataset_manifest.get("dataset_receipt_id")!=gate4.get("dataset_receipt_id") or dataset_manifest.get("dataset_sha256")!=policy.get("dataset_sha256") or sha(dataset_path)!=policy.get("dataset_sha256"):raise FeasibleRobustDecisionTensorError("dataset lineage differs")
 with np.load(dataset_path,allow_pickle=False) as source:states=np.asarray(source["state"],np.float64);actions=np.asarray(source["action"],np.float64);seeds=np.asarray(source["seed"],np.int64)
 ids={name:role_ids(policy,name) for name in policy["local_episode_ranges"]};train=ids["train"];steps=actions.shape[1];maximum=policy["prediction"]["maximum_horizon"]
 train_arrays={"state":states[train,:steps].reshape(-1,13),"action":actions[train].reshape(-1,3),"next_continuous_state":states[train,1:,:12].reshape(-1,12),"next_contact":states[train,1:,12].reshape(-1).astype(np.uint8),"episode_seed":np.repeat(seeds[train],steps),"step_id":np.tile(np.arange(steps,dtype=np.int64),len(train))};artifacts={"train_transitions":_write(output_dir/"train_transitions.npz",train_arrays,policy["train_arrays"])}
 for name in ("calibration","prediction_heldout","stress"):artifacts[name+"_inputs"]=_write(output_dir/(name+"_inputs.npz"),windows(states,actions,ids[name],seeds,maximum),policy["prediction"]["input_arrays"])
 decision=decision_inputs(states,actions,seeds,ids["decision_heldout"],policy["decision"]["prefix_steps"]);artifacts["decision_inputs"]=_write(output_dir/"decision_inputs.npz",decision,policy["decision"]["input_arrays"])
 count_per=policy["prediction"]["windows_per_episode"];commitments={name:target_commitment(states,ids[name],policy["prediction"]["horizons"],count_per) for name in policy["protected_prediction_roles"]};decision_commitment=hashlib.sha256(b"".join(np.asarray(decision[key]).tobytes(order="C") for key in policy["decision"]["input_arrays"])).hexdigest()
 result={"schema":"worldmodel.round668.typed-materialization-manifest.v1","status":"train_tensors_protected_inputs_and_commitments_materialized","gate4_evidence_identity":GATE4_ID,"dataset_receipt_id":dataset_manifest["dataset_receipt_id"],"dataset_sha256":dataset_manifest["dataset_sha256"],"typed_policy_sha256":sha(policy_path),"state_contract":policy["state"],"action_contract":policy["action"],"prediction_horizons":policy["prediction"]["horizons"],"role_episode_counts":{name:len(value) for name,value in ids.items()},"role_seed_sha256":{name:hashlib.sha256(seeds[value].astype("<i8").tobytes()).hexdigest() for name,value in ids.items()},"artifacts":artifacts,"protected_target_commitments":commitments,"decision_input_commitment":decision_commitment,"train_transition_count":len(train_arrays["state"]),"train_targets_materialized":True,"decision_inputs_opened":True,"decision_outcomes_materialized":False,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"decision_outcomes_opened":False,"stress_targets_opened":False,"training_performed":False,"inference_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["typed_materialization_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FeasibleRobustDecisionTensorError","materialize"]
