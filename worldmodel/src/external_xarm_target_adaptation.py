from __future__ import annotations
import hashlib,json,math,os,platform
from pathlib import Path
from typing import Any
import numpy as np
from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical
GATE6_EVIDENCE="ec09b63db63ac9665389cc404efc5b3f4374461c9e3832d25f7b2f03172a59e5";GATE6_RECEIPT="427abbfc0af15e05fc2eb5721e88d4ac59a8c11c48a6edb26b54f6783823a52a";POLICY_SHA256="f180ed2b2534ce811dc273c9377135dac090b8f74095d8e19eb2c602b744c561"
EXPECTED_TENSOR_SHA256={"xarm-target-train-input-values.npy":"198a7a82c0492ca6f0920e357b482491bafb54c552b34b33ed1c8a70f80c59b4","xarm-target-train-target-residual.npy":"7027f29b5934697f56c63192e66f69ec37882ec6c068fa31eb98ab576fd7b302","xarm-target-train-metadata.npy":"88e75add2f7290bbc531ca1835b2b5393b2a18b3d548339aa6773654d6fb3222","xarm-input-descriptor.npy":"05b0a609a52603e3ba8a929b25ff489195d19cb3e2f2181da4199b2bacfbe886","xarm-heldout-episode-test-input-values.npy":"cbb5e331c5d80ceebc70bc9cec56f751d0f2d110734b1c13ae84fdfdecf41610","xarm-heldout-episode-test-metadata.npy":"57b56bea9f1c453ea06e5f9c1ea9d59d9af7db5fb164bca7593f2293c29628e1","xarm-stress-input-values.npy":"3d35ea9bd8c6f4aefd437a4a87fa25cfda6bf236c1187a7adaa0fcaadbdbf95b","xarm-stress-metadata.npy":"efc1aeafb5bd1c627d86ddc5ee42f1145ae707ea8cbae93d0b5adeb3509ce795"}
class ExternalXarmTargetAdaptationError(ValueError):pass
def _load(path):
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalXarmTargetAdaptationError("adaptation JSON differs") from error
 if not isinstance(value,dict):raise ExternalXarmTargetAdaptationError("adaptation JSON root differs")
 return value
def _verify(value,key,expected,schema):
 unsigned=dict(value);stored=unsigned.pop(key,None)
 if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalXarmTargetAdaptationError("predecessor evidence differs")
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _wrap(value):return np.arctan2(np.sin(value),np.cos(value))
def _normalize(values):
 scales=np.ones(28,dtype=np.float64);scales[3:6]=math.pi;scales[17:20]=math.pi
 return (values.astype(np.float64)/scales).astype(np.float32)
def _train(torch,model,values,descriptor,targets,target_scales,optimizer_policy,seed):
 torch.manual_seed(seed);generator=torch.Generator(device="cpu");generator.manual_seed(seed);optimizer=torch.optim.AdamW(model.parameters(),lr=float(optimizer_policy["learning_rate"]),weight_decay=float(optimizer_policy["weight_decay"]));x=torch.from_numpy(np.ascontiguousarray(values,dtype=np.float32));d=torch.from_numpy(np.ascontiguousarray(descriptor,dtype=np.int16));y=torch.from_numpy(np.ascontiguousarray(targets[:,:6]/target_scales,dtype=np.float32));steps=0;final=float("nan");model.train()
 for _ in range(int(optimizer_policy["epochs"])):
  permutation=torch.randperm(x.shape[0],generator=generator);total=0.0;rows=0
  for start in range(0,x.shape[0],int(optimizer_policy["batch_size"])):
   indices=permutation[start:start+int(optimizer_policy["batch_size"])];prediction=model(x[indices],d)[:,:6];loss=torch.mean((prediction-y[indices])**2);optimizer.zero_grad(set_to_none=True);loss.backward();gradient=torch.nn.utils.clip_grad_norm_(model.parameters(),float(optimizer_policy["gradient_norm_clip"]))
   if not bool(torch.isfinite(loss)) or not bool(torch.isfinite(gradient)):raise ExternalXarmTargetAdaptationError("non-finite training value")
   optimizer.step();total+=float(loss.detach())*int(indices.numel());rows+=int(indices.numel());steps+=1
  final=total/rows
 model.eval();return {"epochs_completed":int(optimizer_policy["epochs"]),"optimizer_steps":steps,"final_normalized_train_mse":final,"seed":seed}
def _save(save_file,load_file,safe_open,model,path,model_id,initialization,seed):
 path.parent.mkdir(parents=True,exist_ok=True);state={key:value.detach().cpu().contiguous() for key,value in sorted(model.state_dict().items())};temporary=path.with_suffix(path.suffix+".tmp");metadata={"schema":"worldmodel.round663.xarm-target-trained-typed-token-dynamics.v1","gate6_receipt":GATE6_RECEIPT,"model_id":model_id,"initialization":initialization,"seed":str(seed)};save_file(state,str(temporary),metadata=metadata)
 if path.exists():
  old,new=load_file(str(path),device="cpu"),load_file(str(temporary),device="cpu")
  with safe_open(str(path),framework="pt",device="cpu") as handle:old_meta=handle.metadata()
  with safe_open(str(temporary),framework="pt",device="cpu") as handle:new_meta=handle.metadata()
  if old.keys()!=new.keys() or any(not bool((old[key]==new[key]).all()) for key in old) or old_meta!=new_meta:temporary.unlink();raise ExternalXarmTargetAdaptationError("existing checkpoint differs")
  temporary.unlink()
 else:temporary.replace(path)
 return {"file":path.name,"sha256":_sha(path),"bytes":path.stat().st_size,"model_id":model_id,"initialization":initialization,"seed":seed}
def adapt_external_xarm_target(gate6_certificate_path:Path,gate6_evidence_path:Path,policy_path:Path,bundle_root:Path,source_checkpoint_root:Path,checkpoint_root:Path)->dict[str,Any]:
 try:
  import torch
  from safetensors import safe_open
  from safetensors.torch import load_file,save_file
 except ImportError as error:raise ExternalXarmTargetAdaptationError("PyTorch and SafeTensors are required") from error
 gate6=_load(gate6_certificate_path);evidence=_load(gate6_evidence_path);policy=_load(policy_path);_verify(gate6,"xarm_zero_shot_calibration_receipt_id",GATE6_RECEIPT,"worldmodel.round663.xarm-zero-shot-calibration-certificate.v1");_verify(evidence,"evidence_identity",GATE6_EVIDENCE,"worldmodel.round663.external-xarm-zero-shot-calibration-evidence.v1")
 if _sha(policy_path)!=POLICY_SHA256 or not gate6.get("conditional_adaptation_required") or gate6["zero_shot_calibration"]["accepted"]:raise ExternalXarmTargetAdaptationError("adaptation is not authorized")
 forbidden=[bundle_root/name for name in ("xarm-calibration-target-residual.npy","xarm-heldout-episode-test-target-residual.npy","xarm-stress-target-residual.npy","test-metrics.json")]
 if any(path.exists() for path in forbidden):raise ExternalXarmTargetAdaptationError("forbidden target artifact exists")
 names=["xarm-target-train-input-values.npy","xarm-target-train-target-residual.npy","xarm-target-train-metadata.npy","xarm-input-descriptor.npy","xarm-heldout-episode-test-input-values.npy","xarm-heldout-episode-test-metadata.npy","xarm-stress-input-values.npy","xarm-stress-metadata.npy"];hashes={name:_sha(bundle_root/name) for name in names}
 if hashes!=EXPECTED_TENSOR_SHA256:raise ExternalXarmTargetAdaptationError("Gate 4 tensor identity differs")
 values=np.load(bundle_root/names[0],allow_pickle=False);targets=np.load(bundle_root/names[1],allow_pickle=False);metadata=np.load(bundle_root/names[2],allow_pickle=False);descriptor=np.load(bundle_root/names[3],allow_pickle=False)
 if values.shape!=(4215,28) or targets.shape!=(4215,14) or metadata.shape!=(4215,3) or descriptor.shape!=(28,8) or not np.isfinite(values).all() or not np.isfinite(targets).all():raise ExternalXarmTargetAdaptationError("training tensor differs")
 normalized=_normalize(values);scales=np.asarray(policy["normalization"]["xarm_target_scales"],dtype=np.float64);source_path=source_checkpoint_root/policy["round661_lineage"]["primary_transfer_checkpoint"]["file"]
 if _sha(source_path)!=policy["round661_lineage"]["primary_transfer_checkpoint"]["sha256"]:raise ExternalXarmTargetAdaptationError("initial checkpoint differs")
 training=policy["conditional_target_training"];optimizer_policy=training["optimizer"];os.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8";torch.set_num_threads(1);torch.use_deterministic_algorithms(True);adapted=build_typed_token_dynamics(state_only=False).cpu();adapted.load_state_dict(load_file(str(source_path),device="cpu"),strict=True);scratch_seed=int(training["models"]["target_from_scratch_specialist"]["seed"]);torch.manual_seed(scratch_seed);scratch=build_typed_token_dynamics(state_only=False).cpu();state_seed=int(training["models"]["target_state_only_specialist"]["seed"]);torch.manual_seed(state_seed);state_only=build_typed_token_dynamics(state_only=True).cpu();adapted_seed=int(training["models"]["adapted_shared"]["seed"])
 runs={"adapted_shared":_train(torch,adapted,normalized,descriptor,targets,scales,optimizer_policy,adapted_seed),"target_from_scratch_specialist":_train(torch,scratch,normalized,descriptor,targets,scales,optimizer_policy,scratch_seed),"target_state_only_specialist":_train(torch,state_only,normalized,descriptor,targets,scales,optimizer_policy,state_seed)}
 if any(row["optimizer_steps"]!=408 for row in runs.values()):raise ExternalXarmTargetAdaptationError("optimizer steps differ")
 checkpoints={"adapted_shared":_save(save_file,load_file,safe_open,adapted,checkpoint_root/"round663-adapted-shared.safetensors","adapted_shared","frozen_round661_adapted_shared",adapted_seed),"target_from_scratch_specialist":_save(save_file,load_file,safe_open,scratch,checkpoint_root/"round663-target-from-scratch.safetensors","target_from_scratch_specialist","seeded_from_scratch",scratch_seed),"target_state_only_specialist":_save(save_file,load_file,safe_open,state_only,checkpoint_root/"round663-target-state-only.safetensors","target_state_only_specialist","seeded_from_scratch_action_masked",state_seed)}
 state=values[:,:6].astype(np.float64);action=values[:,14:20].astype(np.float64);pose_error=action-state;pose_error[:,3:6]=_wrap(pose_error[:,3:6]);target=targets[:,:6].astype(np.float64);denominator=np.sum(pose_error*pose_error,axis=0);gain=np.divide(np.sum(pose_error*target,axis=0),denominator,out=np.zeros(6,dtype=np.float64),where=denominator>0);gain=np.clip(gain,0.0,2.0);servo_prediction=pose_error*gain;servo_rmse=float(np.sqrt(np.mean(((servo_prediction-target)/scales)**2)))
 if {name:_sha(bundle_root/name) for name in names}!=hashes or any(path.exists() for path in forbidden):raise ExternalXarmTargetAdaptationError("adaptation mutated tensors or emitted target")
 result={"schema":"worldmodel.round663.xarm-target-adaptation-certificate.v1","status":"single_conditional_xarm_adaptation_complete","gate6_evidence_identity":GATE6_EVIDENCE,"gate6_receipt_id":GATE6_RECEIPT,"policy_sha256":POLICY_SHA256,"trigger":"zero_shot_failed_adaptation_required","retry_count":0,"framework":{"name":"pytorch","version":torch.__version__,"python":platform.python_version(),"device":"cpu"},"deterministic_algorithms":True,"torch_threads":1,"target_training":{"only_role":"target_train","rows":4215,"episode_count":60,"models_trained":3,"optimizer_steps_completed":1224,"runs":runs},"checkpoints":checkpoints,"target_train_proportional_servo":{"fit_role":"target_train","zero_intercept":True,"gain_clip":[0.0,2.0],"per_coordinate_gain":gain.tolist(),"gripper_command_used_as_missing_state_target":False,"target_train_normalized_rmse":servo_rmse},"target_tensor_sha256":hashes,"calibration_targets_reopened":False,"heldout_episode_targets_opened":False,"stress_targets_opened":False,"heldout_metrics_computed":False,"retuning_performed":False,"training_executed":True,"inference_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["xarm_target_adaptation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalXarmTargetAdaptationError","adapt_external_xarm_target"]
