"""Build and preflight a self-contained user-triggered fit bundle without training."""
from __future__ import annotations
import hashlib,json,math,shutil
from pathlib import Path
from typing import Any,Mapping
from safetensors.torch import load as safe_load
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_sha,inspect_fit_execution
from .pytorch_trainer_adapter import _construct,inspect_pytorch_trainer_adapter
from .trainer_adapter_spec import inspect_trainer_adapter_spec
from .training_worker_protocol import ROOT

CONFIRMATION="I_AUTHORIZE_MODEL_TRAINING"
def build_user_training_launch(job_package:Path,fit_envelope:Path,trainer_spec_package:Path,pytorch_binding_package:Path,output_directory:Path)->dict[str,Any]:
 jm,jmh=_package(job_package,"worldmodel-training-job-manifest/1.0","job_id","job");em,emh=_package(fit_envelope,"worldmodel-fit-execution-envelope-manifest/1.0","envelope_id","fit envelope");sm,smh=_package(trainer_spec_package,"worldmodel-trainer-adapter-spec-manifest/1.0","trainer_spec_id","trainer spec");pm,pmh=_package(pytorch_binding_package,"worldmodel-pytorch-trainer-binding-manifest/1.0","binding_id","PyTorch binding")
 inspect_fit_execution(fit_envelope);inspect_trainer_adapter_spec(trainer_spec_package);inspect_pytorch_trainer_adapter(pytorch_binding_package)
 job=_load(job_package.resolve()/"resolved_training_job.json","job");request=_load(fit_envelope.resolve()/"fit_request.json","fit request");spec=_load(trainer_spec_package.resolve()/"trainer_adapter_spec.json","trainer spec");binding=_load(pytorch_binding_package.resolve()/"pytorch_binding.json","PyTorch binding")
 if not (jm["job_id"]==job["job_id"]==request["job_id"]==spec["job_id"]==binding["job_id"]):raise ContractValidationError("launch job lineage differs")
 if request["job_manifest_sha256"]!=jmh or spec["job_manifest_sha256"]!=jmh or binding["trainer_spec_id"]!=spec["trainer_spec_id"] or sm["trainer_spec_id"]!=spec["trainer_spec_id"] or pm["binding_id"]!=binding["binding_id"]:raise ContractValidationError("launch manifest lineage differs")
 fit_bytes=(fit_envelope.resolve()/"fit_rows.jsonl").read_bytes();checkpoint_bytes=(pytorch_binding_package.resolve()/"initialized_model.safetensors").read_bytes()
 scientific={"schema_version":"worldmodel-user-training-launch/1.0","job_id":job["job_id"],"recipe":spec["recipe"],"sources":{"job_manifest_sha256":jmh,"fit_envelope_id":em["envelope_id"],"fit_envelope_manifest_sha256":emh,"trainer_spec_id":sm["trainer_spec_id"],"trainer_spec_manifest_sha256":smh,"pytorch_binding_id":pm["binding_id"],"pytorch_binding_manifest_sha256":pmh},"fit_payload":{"file":"fit_rows.jsonl","sha256":hashlib.sha256(fit_bytes).hexdigest(),"row_count":request["fit_payload"]["row_count"],"allowed_role":"train"},"initialized_checkpoint":{"file":"initialized_model.safetensors","sha256":hashlib.sha256(checkpoint_bytes).hexdigest(),"trained_weights":False},"runtime":{"entrypoint":"python run_user_training.py fit --launch <bundle> --output <directory> --confirm I_AUTHORIZE_MODEL_TRAINING","framework":"pytorch","device":"cpu","maximum_epochs":spec["schedule"]["maximum_epochs"],"batch_size":spec["schedule"]["batch_size"],"random_seeds":spec["determinism"]["random_seeds"],"explicit_confirmation_required":True,"confirmation_sha256":hashlib.sha256(CONFIRMATION.encode()).hexdigest()},"authority":FALSE_AUTHORITY}
 launch_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];launch={**scientific,"launch_id":launch_id};status={"bundle_complete":True,"preflight_passed":False,"fit_entrypoint_available":True,"explicit_confirmation_required":True,"execution_started":False,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0,**FALSE_AUTHORITY};lineage={"schema_version":"worldmodel-user-training-lineage/1.0","launch_id":launch_id,"job_id":job["job_id"],"recipe_id":spec["recipe"]["id"],"source_hashes":scientific["sources"],"fit_role_only":True,"initialized_checkpoint_only":True}
 output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 files={"training_launch.json":_bytes(launch),"trainer_adapter_spec.json":_bytes(spec),"fit_rows.jsonl":fit_bytes,"initialized_model.safetensors":checkpoint_bytes,"source_lineage.json":_bytes(lineage),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{launch_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-user-training-launch-manifest/1.0","launch_id":launch_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return preflight_user_training_launch(output)
def preflight_user_training_launch(launch_directory:Path)->dict[str,Any]:
 p=launch_directory.resolve();m,mh=_package(p,"worldmodel-user-training-launch-manifest/1.0","launch_id","training launch");launch=_load(p/"training_launch.json","training launch");spec=_load(p/"trainer_adapter_spec.json","trainer spec");status=_load(p/"status.json","status");lineage=_load(p/"source_lineage.json","lineage")
 if launch.get("launch_id")!=m["launch_id"] or lineage.get("launch_id")!=m["launch_id"] or launch.get("authority")!=FALSE_AUTHORITY or not status.get("fit_entrypoint_available") or status.get("execution_started") or any(status.get(x) for x in FALSE_AUTHORITY):raise ContractValidationError("launch identity, status, or authority invalid")
 if launch["fit_payload"]["sha256"]!=_sha(p/"fit_rows.jsonl") or launch["initialized_checkpoint"]["sha256"]!=_sha(p/"initialized_model.safetensors") or launch["initialized_checkpoint"]["trained_weights"] is not False:raise ContractValidationError("launch payload or initialized checkpoint differs")
 try:tensors=safe_load((p/"initialized_model.safetensors").read_bytes());module,_,_=_construct(spec);missing,unexpected=module.load_state_dict(tensors,strict=False)
 except Exception as e:raise ContractValidationError("launch model construction failed") from e
 if missing or unexpected:raise ContractValidationError("launch checkpoint tensor keys differ")
 sd=spec["tensor_contract"]["inputs"]["state"][1];ad=spec["tensor_contract"]["inputs"]["action"][1];rows=[]
 try:lines=(p/"fit_rows.jsonl").read_text(encoding="utf-8").splitlines()
 except OSError as e:raise ContractValidationError("fit rows unreadable") from e
 for line in lines:
  try:r=json.loads(line)
  except json.JSONDecodeError as e:raise ContractValidationError("fit row malformed") from e
  if not isinstance(r,Mapping) or r.get("role")!="train" or not isinstance(r.get("contact"),bool):raise ContractValidationError("non-training row in fit bundle")
  for key,size in (("state",sd),("action",ad),("next_state",sd)):
   if not isinstance(r.get(key),list) or len(r[key])!=size or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in r[key]):raise ContractValidationError("fit tensor row invalid")
  rows.append(r)
 if len(rows)!=launch["fit_payload"]["row_count"] or not rows:raise ContractValidationError("fit row count differs")
 return {"launch_id":m["launch_id"],"manifest_sha256":mh,"job_id":launch["job_id"],"recipe":launch["recipe"],"fit_rows_verified":len(rows),"model_tensors_verified":len(tensors),"fit_entrypoint_available":True,"explicit_confirmation_required":True,"execution_started":False,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0}
__all__=["CONFIRMATION","build_user_training_launch","preflight_user_training_launch"]
