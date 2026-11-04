from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_typed_transitions import _target_commitment,_windows,_write
from src.variable_scene_reasoning_contract import canonical
GATE3_ID="a27f7ef6182c07511c4032b100c29c65b73c7037c880368fa815ff43a3e048a2"
POLICY_SHA256="357fff5ddbf5830b2931ad357950c820bc628450d4b1f10bd6e4297607a96486"
class FreshPhysicalDecisionTensorError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionTensorError("typed JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _role_ids(policy:dict[str,Any],name:str)->np.ndarray:
 first,last=policy["local_episode_ranges"][name];return np.arange(first,last,dtype=np.int64)
def _seed_windows(states:np.ndarray,actions:np.ndarray,ids:np.ndarray,seeds:np.ndarray)->dict[str,np.ndarray]:
 values=_windows(states,actions,ids);values["episode_seed"]=seeds[values.pop("episode_id")];return values
def _decision_inputs(states:np.ndarray,actions:np.ndarray,seeds:np.ndarray,ids:np.ndarray,policy:dict[str,Any])->dict[str,np.ndarray]:
 rule=policy["decision"];step=rule["prefix_steps"];offsets=np.asarray(rule["angle_offsets_degrees"],np.float64);candidate=np.empty((len(ids),len(offsets),rule["candidate_horizon"],3),np.float64)
 for row,episode in enumerate(ids):
  state=states[episode,step];direction=state[9:11]-state[3:5];base=np.arctan2(direction[1],direction[0])
  for index,offset in enumerate(offsets):
   angle=base+np.deg2rad(offset);action=np.array([rule["xy_action_magnitude_metres"]*np.cos(angle),rule["xy_action_magnitude_metres"]*np.sin(angle),rule["z_action_metres"]],np.float64);candidate[row,index]=action
 return {"decision_state":states[ids,step].copy(),"replay_prefix":actions[ids,:step].copy(),"candidate_action_sequences":candidate,"episode_seed":seeds[ids].copy(),"angle_offsets_degrees":offsets}
def materialize_fresh_physical_decision_tensors(gate3_path:Path,manifest_path:Path,policy_path:Path,dataset_path:Path,output_dir:Path,output_path:Path)->dict[str,Any]:
 gate3=_load(gate3_path);dataset_manifest=_load(manifest_path);policy=_load(policy_path)
 if not(gate3.get("schema")=="worldmodel.round667.fresh-physical-decision-collection-evidence.v1" and gate3.get("status")=="pass" and gate3.get("evidence_identity")==GATE3_ID and _self_valid(gate3)):raise FreshPhysicalDecisionTensorError("Gate 3 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise FreshPhysicalDecisionTensorError("frozen typed policy differs")
 if not(dataset_manifest.get("dataset_receipt_id")==gate3.get("dataset_receipt_id") and _sha(dataset_path)==policy.get("dataset_sha256")==dataset_manifest.get("dataset_sha256")):raise FreshPhysicalDecisionTensorError("dataset lineage differs")
 with np.load(dataset_path,allow_pickle=False) as source:states=np.asarray(source["state"],np.float64);actions=np.asarray(source["action"],np.float64);seeds=np.asarray(source["seed"],np.int64)
 ids={name:_role_ids(policy,name) for name in policy["local_episode_ranges"]};train=ids["train"]
 train_arrays={"state":states[train,:64].reshape(-1,13),"action":actions[train].reshape(-1,3),"next_continuous_state":states[train,1:,:12].reshape(-1,12),"next_contact":states[train,1:,12].reshape(-1).astype(np.uint8),"episode_seed":np.repeat(seeds[train],64),"step_id":np.tile(np.arange(64,dtype=np.int64),len(train))}
 artifacts={"train_transitions":_write(output_dir/"train_transitions.npz",train_arrays,policy["train_arrays"])}
 for name in ("calibration","prediction_heldout","stress"):artifacts[name+"_inputs"]=_write(output_dir/(name+"_inputs.npz"),_seed_windows(states,actions,ids[name],seeds),policy["prediction"]["input_arrays"])
 decision=_decision_inputs(states,actions,seeds,ids["decision_heldout"],policy);artifacts["decision_inputs"]=_write(output_dir/"decision_inputs.npz",decision,policy["decision"]["input_arrays"])
 commitments={name:_target_commitment(states,ids[name],policy["prediction"]["horizons"]) for name in policy["protected_prediction_roles"]};decision_commitment=hashlib.sha256(b"".join(np.asarray(decision[key]).tobytes(order="C") for key in policy["decision"]["input_arrays"])).hexdigest()
 result={"schema":"worldmodel.round667.fresh-physical-decision-typed-manifest.v1","status":"train_tensors_protected_inputs_and_commitments_materialized","gate3_evidence_identity":GATE3_ID,"dataset_receipt_id":dataset_manifest["dataset_receipt_id"],"dataset_sha256":dataset_manifest["dataset_sha256"],"state_contract":policy["state"],"action_contract":policy["action"],"prediction_horizons":policy["prediction"]["horizons"],"role_episode_counts":{name:len(value) for name,value in ids.items()},"role_seed_sha256":{name:hashlib.sha256(seeds[value].astype("<i8").tobytes()).hexdigest() for name,value in ids.items()},"artifacts":artifacts,"protected_target_commitments":commitments,"decision_input_commitment":decision_commitment,"train_transition_count":len(train_arrays["state"]),"train_targets_materialized":True,"decision_inputs_opened":True,"decision_outcomes_materialized":False,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"decision_outcomes_opened":False,"stress_targets_opened":False,"training_executed":False,"inference_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["typed_materialization_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FreshPhysicalDecisionTensorError","materialize_fresh_physical_decision_tensors"]
