from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical
GATE7_EVIDENCE="7b621df651ff48af1bd6a362b3b24b35279866d1c8a71a43bb83f622b56298f9";GATE7_RECEIPT="f0193a9e0bc8a0cd10aa077b8f3c9c99bead720568d5a22a726bc79b3a50261b";POLICY_SHA256="f180ed2b2534ce811dc273c9377135dac090b8f74095d8e19eb2c602b744c561"
EXPECTED_INPUT_SHA256={"xarm-heldout-episode-test-input-values.npy":"cbb5e331c5d80ceebc70bc9cec56f751d0f2d110734b1c13ae84fdfdecf41610","xarm-heldout-episode-test-metadata.npy":"57b56bea9f1c453ea06e5f9c1ea9d59d9af7db5fb164bca7593f2293c29628e1","xarm-stress-input-values.npy":"3d35ea9bd8c6f4aefd437a4a87fa25cfda6bf236c1187a7adaa0fcaadbdbf95b","xarm-stress-metadata.npy":"efc1aeafb5bd1c627d86ddc5ee42f1145ae707ea8cbae93d0b5adeb3509ce795","xarm-input-descriptor.npy":"05b0a609a52603e3ba8a929b25ff489195d19cb3e2f2181da4199b2bacfbe886"}
class ExternalXarmHeldoutEvaluationError(ValueError):pass
def _load(path):
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalXarmHeldoutEvaluationError("heldout JSON differs") from error
 if not isinstance(value,dict):raise ExternalXarmHeldoutEvaluationError("heldout JSON root differs")
 return value
def _verify(value,key,expected,schema):
 unsigned=dict(value);stored=unsigned.pop(key,None)
 if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalXarmHeldoutEvaluationError("predecessor evidence differs")
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _wrap(value):return np.arctan2(np.sin(value),np.cos(value))
def _normalize(values):
 scales=np.ones(28,dtype=np.float64);scales[3:6]=math.pi;scales[17:20]=math.pi
 return (values.astype(np.float64)/scales).astype(np.float32)
def _metric(actual,predicted,scales):
 error=predicted.astype(np.float64)-actual.astype(np.float64);error[:,3:6]=_wrap(error[:,3:6]);normalized=error/scales
 return {"normalized_rmse":float(np.sqrt(np.mean(normalized**2))),"normalized_mae":float(np.mean(np.abs(normalized))),"translation_native_rmse":float(np.sqrt(np.mean(error[:,:3]**2))),"orientation_wrapped_radians_rmse":float(np.sqrt(np.mean(error[:,3:6]**2)))}
def _model_predict(torch,model,values,descriptor,scales,batch=1024):
 outputs=[];normalized=_normalize(values);d=torch.from_numpy(np.ascontiguousarray(descriptor,dtype=np.int16))
 with torch.inference_mode():
  for start in range(0,len(values),batch):outputs.append(model(torch.from_numpy(normalized[start:start+batch]),d)[:,:6].cpu().numpy().astype(np.float64)*scales)
 return np.concatenate(outputs) if outputs else np.empty((0,6),dtype=np.float64)
def _load_model(load_file,path,state_only,expected_hash):
 if _sha(path)!=expected_hash:raise ExternalXarmHeldoutEvaluationError("checkpoint differs")
 model=build_typed_token_dynamics(state_only=state_only).cpu();model.load_state_dict(load_file(str(path),device="cpu"),strict=True);model.eval();return model
def _open_targets(cache_root,episodes,metadata,inputs):
 try:import pyarrow.parquet as pq
 except ImportError as error:raise ExternalXarmHeldoutEvaluationError("PyArrow is required") from error
 table=pq.read_table(cache_root/"data/chunk-000/file-000.parquet",columns=["observation.state","action"]);states=table["observation.state"].to_pylist();actions=table["action"].to_pylist();episode_rows=pq.read_table(cache_root/"meta/episodes/chunk-000/file-000.parquet",columns=["dataset_from_index","dataset_to_index"]).to_pylist();expected_inputs=[];expected_metadata=[];targets=[];records=[]
 for episode in sorted(episodes):
  start,stop=int(episode_rows[episode]["dataset_from_index"]),int(episode_rows[episode]["dataset_to_index"])
  for index in range(start,stop-3):
   frame=index-start;state=np.asarray(states[index][:6],dtype=np.float64);future=np.asarray(states[index+3][:6],dtype=np.float64);residual=future-state;residual[3:6]=_wrap(residual[3:6]);expected_inputs.append(list(state)+[0.0]*8+list(actions[index])+[0.0]*7);expected_metadata.append([3,episode,frame]);targets.append(residual.tolist());records.append({"episode_index":episode,"frame_index":frame,"target_frame_index":frame+3,"state_tp3_pose":states[index+3][:6]})
 if not np.array_equal(np.asarray(expected_inputs,dtype=np.float32),inputs) or not np.array_equal(np.asarray(expected_metadata,dtype=np.int32),metadata):raise ExternalXarmHeldoutEvaluationError("opened role differs from committed inputs")
 return np.asarray(targets,dtype=np.float64),hashlib.sha256(canonical(records)).hexdigest()
def _rollout(torch,models,values,targets,metadata,descriptor,scales,servo_gain,horizons):
 row_by_key={(int(row[1]),int(row[2])):index for index,row in enumerate(metadata)};result={}
 for horizon in horizons:
  starts=[index for index,row in enumerate(metadata) if all((int(row[1]),int(row[2])+3*step) in row_by_key for step in range(horizon))];starts=np.asarray(starts,dtype=np.int64);true_state=values[starts,:6].astype(np.float64).copy();predicted={name:true_state.copy() for name in models};persistence=true_state.copy();servo=true_state.copy()
  for step in range(horizon):
   rows=np.asarray([row_by_key[(int(metadata[index,1]),int(metadata[index,2])+3*step)] for index in starts],dtype=np.int64);true_state+=targets[rows];true_state[:,3:6]=_wrap(true_state[:,3:6]);action=values[rows,14:20].astype(np.float64);servo_error=action-servo;servo_error[:,3:6]=_wrap(servo_error[:,3:6]);servo+=servo_error*servo_gain;servo[:,3:6]=_wrap(servo[:,3:6])
   for name,model in models.items():
    model_input=values[rows].copy();model_input[:,:6]=predicted[name];predicted[name]+=_model_predict(torch,model,model_input,descriptor,scales);predicted[name][:,3:6]=_wrap(predicted[name][:,3:6])
  metrics={name:_metric(true_state,state,scales) for name,state in predicted.items()};metrics["persistence"]=_metric(true_state,persistence,scales);metrics["target_train_proportional_servo"]=_metric(true_state,servo,scales);result[str(horizon)]={"eligible_start_count":int(len(starts)),"models":metrics}
 return result
def evaluate_external_xarm_heldout(gate7_certificate_path:Path,gate7_evidence_path:Path,gate6_certificate_path:Path,policy_path:Path,role_certificate_path:Path,bundle_root:Path,cache_root:Path,checkpoint_root:Path,source_checkpoint_root:Path)->dict[str,Any]:
 try:
  import torch
  from safetensors.torch import load_file
 except ImportError as error:raise ExternalXarmHeldoutEvaluationError("PyTorch and SafeTensors are required") from error
 gate7,evidence,gate6,policy,roles=map(_load,(gate7_certificate_path,gate7_evidence_path,gate6_certificate_path,policy_path,role_certificate_path));_verify(gate7,"xarm_target_adaptation_receipt_id",GATE7_RECEIPT,"worldmodel.round663.xarm-target-adaptation-certificate.v1");_verify(evidence,"evidence_identity",GATE7_EVIDENCE,"worldmodel.round663.external-xarm-target-adaptation-evidence.v1")
 if _sha(policy_path)!=POLICY_SHA256 or gate7.get("retry_count")!=0:raise ExternalXarmHeldoutEvaluationError("heldout policy lineage differs")
 forbidden=[bundle_root/name for name in ("xarm-calibration-target-residual.npy","xarm-heldout-episode-test-target-residual.npy","xarm-stress-target-residual.npy","test-metrics.json")]
 if any(path.exists() for path in forbidden):raise ExternalXarmHeldoutEvaluationError("forbidden raw target artifact exists")
 hashes={name:_sha(bundle_root/name) for name in EXPECTED_INPUT_SHA256}
 if hashes!=EXPECTED_INPUT_SHA256:raise ExternalXarmHeldoutEvaluationError("Gate 4 input identity differs")
 descriptor=np.load(bundle_root/"xarm-input-descriptor.npy",allow_pickle=False);specs={"adapted_shared":(checkpoint_root/"round663-adapted-shared.safetensors",False,gate7["checkpoints"]["adapted_shared"]["sha256"]),"target_from_scratch_specialist":(checkpoint_root/"round663-target-from-scratch.safetensors",False,gate7["checkpoints"]["target_from_scratch_specialist"]["sha256"]),"target_state_only_specialist":(checkpoint_root/"round663-target-state-only.safetensors",True,gate7["checkpoints"]["target_state_only_specialist"]["sha256"]),"round661_multiembodiment_zero_shot":(source_checkpoint_root/"round661-adapted-shared.safetensors",False,policy["round661_lineage"]["primary_transfer_checkpoint"]["sha256"]),"round661_aloha_only_zero_shot":(source_checkpoint_root/"round661-source-conditioned.safetensors",False,policy["round661_lineage"]["zero_shot_baseline_checkpoint"]["sha256"])};models={name:_load_model(load_file,*spec) for name,spec in specs.items()};torch.set_num_threads(1);torch.use_deterministic_algorithms(True);scales=np.asarray(policy["normalization"]["xarm_target_scales"],dtype=np.float64);servo_gain=np.asarray(gate7["target_train_proportional_servo"]["per_coordinate_gain"],dtype=np.float64);role_outputs={}
 for source_role,prefix in (("heldout_episode_test","xarm-heldout-episode-test"),("stress","xarm-stress")):
  values=np.load(bundle_root/f"{prefix}-input-values.npy",allow_pickle=False);metadata=np.load(bundle_root/f"{prefix}-metadata.npy",allow_pickle=False);targets,commitment=_open_targets(cache_root,roles["roles"][source_role]["episode_indices"],metadata,values)
  if commitment!=roles["roles"][source_role]["target_commitment_sha256"]:raise ExternalXarmHeldoutEvaluationError("target commitment differs")
  predictions={name:_model_predict(torch,model,values,descriptor,scales) for name,model in models.items()};predictions["persistence"]=np.zeros_like(targets);pose_error=values[:,14:20].astype(np.float64)-values[:,:6].astype(np.float64);pose_error[:,3:6]=_wrap(pose_error[:,3:6]);predictions["target_train_proportional_servo"]=pose_error*servo_gain;permuted=values.copy();shift=int(policy["zero_shot_calibration"]["action_permutation"]["shift"])
  for episode in sorted(set(int(value) for value in metadata[:,1])):
   indices=np.flatnonzero(metadata[:,1]==episode);permuted[indices,14:21]=np.roll(values[indices,14:21],shift=shift,axis=0)
  predictions["adapted_action_permuted"]=_model_predict(torch,models["adapted_shared"],permuted,descriptor,scales);aggregate={name:_metric(targets,prediction,scales) for name,prediction in predictions.items()};per_episode={};adapted_scores=[];zero_shot_scores=[];radius=float(gate6["zero_shot_calibration"]["conformal_normalized_radius"])
  for episode in sorted(set(int(value) for value in metadata[:,1])):
   indices=np.flatnonzero(metadata[:,1]==episode);per_episode[str(episode)]={name:_metric(targets[indices],prediction[indices],scales) for name,prediction in predictions.items()}
   for model_name,rows in (("adapted_shared",adapted_scores),("round661_multiembodiment_zero_shot",zero_shot_scores)):
    error=predictions[model_name][indices]-targets[indices];error[:,3:6]=_wrap(error[:,3:6]);score=float(np.max(np.abs(error)/scales));rows.append({"episode_index":episode,"score":score,"covered":score<=radius})
  rollouts=_rollout(torch,models,values,targets,metadata,descriptor,scales,servo_gain,policy["metrics"]["rollout"]["horizons"]);role_outputs[source_role]={"target_open_count":1,"target_commitment_sha256":commitment,"episode_count":len(set(int(value) for value in metadata[:,1])),"transition_count":int(len(values)),"aggregate_one_response_step":aggregate,"per_episode_one_response_step":per_episode,"rollout":rollouts,"conformal":{"radius":radius,"zero_shot_reference_scores":zero_shot_scores,"zero_shot_formal_claim":policy["zero_shot_calibration"]["whole_episode_conformal"]["formal_claim"],"adapted_scores_diagnostic_only":adapted_scores,"adapted_formal_coverage_claim":False}}
 heldout=role_outputs["heldout_episode_test"];metric=heldout["aggregate_one_response_step"];rollout5=heldout["rollout"]["5"]["models"];thresholds=policy["heldout_evaluation"]["heldout_episode_acceptance"];a=metric["adapted_shared"]["normalized_rmse"];criteria={"beats_persistence":a<=thresholds["adapted_maximum_normalized_rmse_fraction_of_persistence"]*metric["persistence"]["normalized_rmse"],"beats_target_train_proportional_servo":a<=thresholds["adapted_maximum_normalized_rmse_fraction_of_target_train_proportional_servo"]*metric["target_train_proportional_servo"]["normalized_rmse"],"competitive_with_target_scratch":a<=thresholds["adapted_maximum_normalized_rmse_fraction_of_target_from_scratch_specialist"]*metric["target_from_scratch_specialist"]["normalized_rmse"],"beats_target_state_only":a<=thresholds["adapted_maximum_normalized_rmse_fraction_of_target_state_only_specialist"]*metric["target_state_only_specialist"]["normalized_rmse"],"action_permutation_increases_error":metric["adapted_action_permuted"]["normalized_rmse"]>=(1+thresholds["action_permutation_minimum_rmse_increase_fraction"])*a,"horizon5_beats_persistence":rollout5["adapted_shared"]["normalized_rmse"]<=thresholds["horizon5_adapted_maximum_normalized_rmse_fraction_of_persistence"]*rollout5["persistence"]["normalized_rmse"]};accepted=all(criteria.values());negative_policy=policy["heldout_evaluation"]["negative_transfer"];negative={"adapted_exceeds_target_specialist":a>negative_policy["flag_if_adapted_rmse_exceeds_target_specialist_fraction"]*metric["target_from_scratch_specialist"]["normalized_rmse"],"adapted_horizon5_exceeds_persistence":rollout5["adapted_shared"]["normalized_rmse"]>rollout5["persistence"]["normalized_rmse"]}
 if {name:_sha(bundle_root/name) for name in EXPECTED_INPUT_SHA256}!=hashes or any(path.exists() for path in forbidden):raise ExternalXarmHeldoutEvaluationError("evaluation mutated inputs or emitted targets")
 result={"schema":"worldmodel.round663.xarm-heldout-evaluation-certificate.v1","status":"heldout_accepted" if accepted else "heldout_rejected","gate7_evidence_identity":GATE7_EVIDENCE,"gate7_receipt_id":GATE7_RECEIPT,"policy_sha256":POLICY_SHA256,"models_frozen_before_open":list(models),"checkpoint_sha256":{name:spec[2] for name,spec in specs.items()},"roles":role_outputs,"heldout_acceptance_criteria":criteria,"heldout_accepted":accepted,"negative_transfer":negative,"negative_transfer_detected":any(negative.values()),"heldout_episode_target_open_count":1,"stress_target_open_count":1,"raw_target_artifact_emitted":False,"retuning_performed":False,"retry_count":0,"training_executed":False,"inference_executed":True,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["xarm_heldout_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalXarmHeldoutEvaluationError","evaluate_external_xarm_heldout"]
