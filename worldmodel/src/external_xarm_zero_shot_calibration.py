from __future__ import annotations
import hashlib,json,math,platform
from pathlib import Path
from typing import Any
import numpy as np
from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical

PREREGISTRATION_EVIDENCE="4b56e4999b15129f5dec5c3c1fda61aaebf9daf25ad4f59213a7b3c13ed2caa8"
PREREGISTRATION_RECEIPT="7cadf510e521085282363e9f4a3d7ef71a1a4dc84964c98f9378b96b2d5dc4d5"
POLICY_SHA256="f180ed2b2534ce811dc273c9377135dac090b8f74095d8e19eb2c602b744c561"
class ExternalXarmZeroShotCalibrationError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalXarmZeroShotCalibrationError("calibration JSON differs") from error
 if not isinstance(value,dict):raise ExternalXarmZeroShotCalibrationError("calibration JSON root differs")
 return value
def _verify(value,key,expected,schema):
 unsigned=dict(value);stored=unsigned.pop(key,None)
 if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalXarmZeroShotCalibrationError("predecessor evidence differs")
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _wrap(value):return np.arctan2(np.sin(value),np.cos(value))
def _normalize(values):
 scales=np.ones(28,dtype=np.float64);scales[3:6]=math.pi;scales[17:20]=math.pi
 return (values.astype(np.float64)/scales).astype(np.float32)
def _predict(torch,checkpoint,values,descriptor,target_scales):
 from safetensors.torch import load_file
 model=build_typed_token_dynamics(state_only=False).cpu();model.load_state_dict(load_file(str(checkpoint),device="cpu"),strict=True);model.eval()
 with torch.inference_mode():output=model(torch.from_numpy(np.ascontiguousarray(_normalize(values))),torch.from_numpy(np.ascontiguousarray(descriptor,dtype=np.int16))).cpu().numpy()
 return output[:,:6].astype(np.float64)*target_scales
def _metric(actual,predicted,scales):
 error=predicted.astype(np.float64)-actual.astype(np.float64);error[:,3:6]=_wrap(error[:,3:6]);normalized=error/scales
 return {"normalized_rmse":float(np.sqrt(np.mean(normalized**2))),"normalized_mae":float(np.mean(np.abs(normalized))),"translation_native_rmse":float(np.sqrt(np.mean(error[:,:3]**2))),"orientation_wrapped_radians_rmse":float(np.sqrt(np.mean(error[:,3:6]**2)))}
def calibrate_external_xarm_zero_shot(preregistration_path:Path,preregistration_evidence_path:Path,policy_path:Path,role_certificate_path:Path,bundle_root:Path,cache_root:Path,checkpoint_root:Path)->dict[str,Any]:
 try:
  import torch
  import pyarrow.parquet as pq
 except ImportError as error:raise ExternalXarmZeroShotCalibrationError("PyTorch PyArrow and SafeTensors are required") from error
 prereg=_load(preregistration_path);evidence=_load(preregistration_evidence_path);policy=_load(policy_path);roles=_load(role_certificate_path)
 _verify(prereg,"xarm_evaluation_preregistration_receipt_id",PREREGISTRATION_RECEIPT,"worldmodel.round663.xarm-cross-embodiment-evaluation-preregistration-certificate.v1");_verify(evidence,"evidence_identity",PREREGISTRATION_EVIDENCE,"worldmodel.round663.external-xarm-evaluation-preregistration-evidence.v1")
 if _sha(policy_path)!=POLICY_SHA256 or prereg.get("policy_sha256")!=POLICY_SHA256 or evidence.get("xarm_evaluation_preregistration_receipt_id")!=PREREGISTRATION_RECEIPT:raise ExternalXarmZeroShotCalibrationError("Gate 5 policy lineage differs")
 forbidden=[bundle_root/name for name in ("xarm-calibration-target-residual.npy","xarm-heldout-episode-test-target-residual.npy","xarm-stress-target-residual.npy","test-metrics.json")]
 if any(path.exists() for path in forbidden):raise ExternalXarmZeroShotCalibrationError("forbidden target artifact exists")
 required=["xarm-calibration-input-values.npy","xarm-calibration-metadata.npy","xarm-input-descriptor.npy","xarm-heldout-episode-test-input-values.npy","xarm-heldout-episode-test-metadata.npy","xarm-stress-input-values.npy","xarm-stress-metadata.npy"]
 hashes_before={name:_sha(bundle_root/name) for name in required};x=np.load(bundle_root/required[0],allow_pickle=False);metadata=np.load(bundle_root/required[1],allow_pickle=False);descriptor=np.load(bundle_root/required[2],allow_pickle=False)
 if x.shape!=(958,28) or metadata.shape!=(958,3) or descriptor.shape!=(28,8) or not np.isfinite(x).all():raise ExternalXarmZeroShotCalibrationError("calibration tensor differs")
 table=pq.read_table(cache_root/"data/chunk-000/file-000.parquet",columns=["observation.state","action","task_index"]);states=table["observation.state"].to_pylist();actions=table["action"].to_pylist();episode_rows=pq.read_table(cache_root/"meta/episodes/chunk-000/file-000.parquet",columns=["dataset_from_index","dataset_to_index"]).to_pylist();expected_inputs=[];expected_metadata=[];targets=[];target_records=[]
 for episode in sorted(roles["roles"]["calibration"]["episode_indices"]):
  start,stop=int(episode_rows[episode]["dataset_from_index"]),int(episode_rows[episode]["dataset_to_index"])
  for index in range(start,stop-3):
   frame=index-start;state=np.asarray(states[index][:6],dtype=np.float64);future=np.asarray(states[index+3][:6],dtype=np.float64);residual=future-state;residual[3:6]=_wrap(residual[3:6]);expected_inputs.append(list(state)+[0.0]*8+list(actions[index])+[0.0]*7);expected_metadata.append([3,episode,frame]);targets.append(residual.tolist());target_records.append({"episode_index":episode,"frame_index":frame,"target_frame_index":frame+3,"state_tp3_pose":states[index+3][:6]})
 if not np.array_equal(np.asarray(expected_inputs,dtype=np.float32),x) or not np.array_equal(np.asarray(expected_metadata,dtype=np.int32),metadata):raise ExternalXarmZeroShotCalibrationError("opened calibration inputs differ")
 target_commitment=hashlib.sha256(canonical(target_records)).hexdigest()
 if target_commitment!=roles["roles"]["calibration"]["target_commitment_sha256"]:raise ExternalXarmZeroShotCalibrationError("opened calibration target commitment differs")
 actual=np.asarray(targets,dtype=np.float64);scales=np.asarray(policy["normalization"]["xarm_target_scales"],dtype=np.float64);primary_path=checkpoint_root/policy["round661_lineage"]["primary_transfer_checkpoint"]["file"];source_path=checkpoint_root/policy["round661_lineage"]["zero_shot_baseline_checkpoint"]["file"]
 if _sha(primary_path)!=policy["round661_lineage"]["primary_transfer_checkpoint"]["sha256"] or _sha(source_path)!=policy["round661_lineage"]["zero_shot_baseline_checkpoint"]["sha256"]:raise ExternalXarmZeroShotCalibrationError("frozen checkpoint differs")
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);primary=_predict(torch,primary_path,x,descriptor,scales);source_only=_predict(torch,source_path,x,descriptor,scales);permuted=x.copy();shift=int(policy["zero_shot_calibration"]["action_permutation"]["shift"])
 for episode in sorted(set(int(value) for value in metadata[:,1])):
  indices=np.flatnonzero(metadata[:,1]==episode);permuted[indices,14:21]=np.roll(x[indices,14:21],shift=shift,axis=0)
 permuted_prediction=_predict(torch,primary_path,permuted,descriptor,scales);predictions={"primary_multiembodiment":primary,"aloha_source_only":source_only,"persistence":np.zeros_like(primary),"action_permuted":permuted_prediction};aggregate={name:_metric(actual,prediction,scales) for name,prediction in predictions.items()};per_episode={};scores=[]
 for episode in sorted(set(int(value) for value in metadata[:,1])):
  indices=np.flatnonzero(metadata[:,1]==episode);per_episode[str(episode)]={name:_metric(actual[indices],prediction[indices],scales) for name,prediction in predictions.items()};error=primary[indices]-actual[indices];error[:,3:6]=_wrap(error[:,3:6]);scores.append({"episode_index":episode,"score":float(np.max(np.abs(error)/scales))})
 rank=int(policy["zero_shot_calibration"]["whole_episode_conformal"]["order_statistic_rank"]);radius=sorted(row["score"] for row in scores)[rank-1];acceptance=policy["zero_shot_acceptance"];p=aggregate["primary_multiembodiment"]["normalized_rmse"];criteria={"all_metrics_finite":all(math.isfinite(float(value)) for metric in aggregate.values() for value in metric.values()),"beats_persistence":p<=acceptance["primary_maximum_normalized_rmse_fraction_of_persistence"]*aggregate["persistence"]["normalized_rmse"],"beats_aloha_source_only":p<=acceptance["primary_maximum_normalized_rmse_fraction_of_aloha_source_only"]*aggregate["aloha_source_only"]["normalized_rmse"],"action_permutation_increases_error":aggregate["action_permuted"]["normalized_rmse"]>=(1+acceptance["action_permutation_minimum_rmse_increase_fraction"])*p};accepted=all(criteria.values())
 if {name:_sha(bundle_root/name) for name in required}!=hashes_before or any(path.exists() for path in forbidden):raise ExternalXarmZeroShotCalibrationError("calibration mutated frozen tensors or emitted target")
 result={"schema":"worldmodel.round663.xarm-zero-shot-calibration-certificate.v1","status":"zero_shot_accepted_xarm_training_forbidden" if accepted else "zero_shot_failed_xarm_adaptation_required","preregistration_receipt_id":PREREGISTRATION_RECEIPT,"preregistration_evidence_identity":PREREGISTRATION_EVIDENCE,"policy_sha256":POLICY_SHA256,"framework":{"name":"pytorch","version":torch.__version__,"python":platform.python_version(),"device":"cpu"},"deterministic_algorithms":True,"torch_threads":1,"models_evaluated":["frozen_round661_adapted_shared","frozen_round661_aloha_source_conditioned","persistence","primary_action_permuted"],"zero_shot_calibration":{"role":"calibration","target_open_count":1,"target_commitment_sha256":target_commitment,"episode_count":14,"transition_count":958,"aggregate_metrics":aggregate,"per_episode_metrics":per_episode,"episode_conformal_scores":scores,"conformal_rank":rank,"conformal_normalized_radius":radius,"formal_claim":policy["zero_shot_calibration"]["whole_episode_conformal"]["formal_claim"],"acceptance_criteria":criteria,"accepted":accepted},"conditional_adaptation_required":not accepted,"calibration_target_artifact_emitted":False,"heldout_episode_targets_opened":False,"stress_targets_opened":False,"heldout_metrics_computed":False,"retuning_performed":False,"training_executed":False,"inference_executed":True,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["xarm_zero_shot_calibration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalXarmZeroShotCalibrationError","calibrate_external_xarm_zero_shot"]
