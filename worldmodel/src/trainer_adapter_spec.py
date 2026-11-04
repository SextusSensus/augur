"""Compile a framework-neutral trainer contract without importing a training framework."""
from __future__ import annotations
import hashlib,json,math,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_sha
from .training_worker_protocol import ROOT

def _provider(path:Path,job:Mapping[str,Any])->tuple[Mapping[str,Any],str]:
 p=_load(path,"analytic provider")
 if set(p)!={"schema_version","provider","interface","operator","authority"} or p["schema_version"]!="worldmodel-analytic-training-provider/1.0" or p["authority"]!=FALSE_AUTHORITY:raise ContractValidationError("analytic provider schema or authority invalid")
 provider,interface,operator=p["provider"],p["interface"],p["operator"]
 if provider!={"id":"planar-kinematic-baseline","version":"1.0.0","kind":"closed-form-state-transition"}:raise ContractValidationError("analytic provider identity invalid")
 expected={"state_dimension":job["recipe"]["state_dimension"],"action_dimension":job["recipe"]["action_dimension"],"control_mode":job["recipe"]["control_mode"],"frame":"world","length_unit":"m","velocity_unit":"m/s","control_dt_s":1.0}
 if interface!=expected or operator!={"equation":"f_analytic(s,a)=[s0+a0*dt,s1+a1*dt,s2,s3]","output":"analytic_next_state","contact_baseline_logit":-6.0}:raise ContractValidationError("analytic provider interface or operator invalid")
 return p,_sha(path)
def compile_trainer_adapter_spec(job_package:Path,output_directory:Path,analytic_provider:Path|None=None)->dict[str,Any]:
 manifest,manifest_hash=_package(job_package,"worldmodel-training-job-manifest/1.0","job_id","job");job=_load(job_package.resolve()/"resolved_training_job.json","resolved job")
 if manifest["job_id"]!=job.get("job_id") or job.get("status")!={"evaluated":False,"execution_authorized":False,"hardware_approved":False,"planned":True,"simulation_eligible":False,"trained":False,"validated":True}:raise ContractValidationError("job identity or status invalid")
 recipe=job["recipe"];kind=recipe["id"]
 if kind not in {"learned-physical-transition","hybrid-analytic-residual"} or recipe["version"]!="1.0.0":raise ContractValidationError("recipe unsupported")
 if not all(isinstance(recipe[x],int) and not isinstance(recipe[x],bool) and recipe[x]>0 for x in ("state_dimension","action_dimension")):raise ContractValidationError("recipe dimensions invalid")
 resources=job.get("resources",{});execution=job.get("execution",{})
 if set(resources)!={"estimated_peak_memory_gb","estimated_compute_hours","row_count"} or not all(isinstance(resources[x],(int,float)) and not isinstance(resources[x],bool) and math.isfinite(resources[x]) and resources[x]>0 for x in resources):raise ContractValidationError("job resources invalid")
 if resources["estimated_peak_memory_gb"]>execution.get("maximum_memory_gb",0) or resources["estimated_compute_hours"]>execution.get("maximum_wall_hours",0):raise ContractValidationError("job resources exceed execution limits")
 provider_ref=None
 if kind=="hybrid-analytic-residual":
  if analytic_provider is None:raise ContractValidationError("hybrid trainer requires analytic provider")
  provider,provider_hash=_provider(analytic_provider.resolve(),job);provider_ref={"id":provider["provider"]["id"],"version":provider["provider"]["version"],"sha256":provider_hash,"equation":provider["operator"]["equation"],"output":provider["operator"]["output"]}
 elif analytic_provider is not None:raise ContractValidationError("learned trainer forbids unused analytic provider")
 sd,ad=recipe["state_dimension"],recipe["action_dimension"]
 tensors={"batch_axis":"B","dtype":"float32","inputs":{"state":["B",sd],"action":["B",ad]},"targets":{"next_state":["B",sd],"contact":["B",1]},"finite_values_required":True,"role_routing":{"fit":"train","selection":"validation","calibration":"calibration","final_evaluation":"test"}}
 if kind=="learned-physical-transition":
  model={"family":"mlp-direct-transition","input_dimension":sd+ad,"hidden_dimensions":[128,128],"activation":"silu","layer_norm":True,"outputs":{"next_state_mean":sd,"contact_logit":1},"parameter_initialization":"seeded-xavier-uniform"}
  composition={"next_state_prediction":"next_state_mean","contact_prediction":"sigmoid(contact_logit)","trainable_component":"complete transition predictor"}
  loss={"total_equation":"L=mean(||next_state_mean-next_state||_2^2)+0.25*BCEWithLogits(contact_logit,contact)","terms":[{"id":"next_state_mse","weight":1.0,"reduction":"mean"},{"id":"contact_bce_logits","weight":0.25,"reduction":"mean"}]}
 else:
  model={"family":"mlp-bounded-analytic-residual","input_dimension":sd+ad+sd,"hidden_dimensions":[128,128],"activation":"silu","layer_norm":True,"outputs":{"raw_residual":sd,"residual_log_scale":sd,"contact_residual_logit":1},"parameter_initialization":"seeded-xavier-uniform"}
  composition={"residual_bound":[0.5]*sd,"residual_equation":"r=bound*tanh(raw_residual)","next_state_prediction":"analytic_next_state+r","contact_prediction":"sigmoid(-6.0+contact_residual_logit)","trainable_component":"bounded residual and uncertainty heads"}
  loss={"total_equation":"L=mean(sum(exp(-2*l)*(next_state-(analytic_next_state+r))^2+2*l))+0.25*BCEWithLogits(-6+contact_residual_logit,contact)","terms":[{"id":"heteroscedastic_residual_nll","weight":1.0,"reduction":"mean"},{"id":"contact_residual_bce_logits","weight":0.25,"reduction":"mean"}]}
 optimizer={"id":"adamw","learning_rate":0.0003,"betas":[0.9,0.999],"epsilon":1e-8,"weight_decay":0.0001,"gradient_norm_clip":1.0,"nonfinite_gradient_policy":"reject-step-and-fail-after-3"}
 train_rows=job["data_roles"]["role_counts"]["train"];batch=min(64,train_rows)
 schedule={"batch_size":batch,"maximum_epochs":1000,"shuffle_train_only":True,"early_stopping":{"metric":"validation_total_loss","mode":"min","patience_epochs":50,"minimum_delta":1e-6},"selection":"minimum finite validation_total_loss; tie-break earliest epoch","calibration":recipe["calibration"],"test_access":"single-use-after-calibration"}
 determinism={"random_seeds":job["execution"]["random_seeds"],"seed_scope":["parameter_initialization","train_shuffle"],"validation_shuffle":False,"calibration_shuffle":False,"test_shuffle":False,"deterministic_kernel_required":True}
 checkpoint={"schema_version":"worldmodel-safe-tensor-map/1.0","serialization":"non-executable numeric tensor map","pickle_forbidden":True,"required":{"model_parameters":True,"optimizer_state":True,"epoch":True,"random_seed":True,"recipe_hash":job["inputs"]["recipe_sha256"],"job_manifest_sha256":manifest_hash,"analytic_provider_sha256":provider_ref["sha256"] if provider_ref else None},"resume_exact":True}
 scientific={"schema_version":"worldmodel-trainer-adapter-spec/1.0","job_id":job["job_id"],"job_manifest_sha256":manifest_hash,"recipe":{"id":kind,"version":recipe["version"],"sha256":job["inputs"]["recipe_sha256"]},"tensor_contract":tensors,"model":model,"composition":composition,"loss":loss,"optimizer":optimizer,"schedule":schedule,"determinism":determinism,"checkpoint":checkpoint,"resources":job["resources"],"analytic_provider":provider_ref,"authority":FALSE_AUTHORITY,"status":{"compiled":True,"framework_bound":False,"execution_available":False,"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 spec_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];spec={**scientific,"trainer_spec_id":spec_id};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 report={"schema_version":"worldmodel-trainer-adapter-compile-report/1.0","trainer_spec_id":spec_id,"job_verified":True,"recipe_mapped":True,"tensor_dimensions_closed":True,"role_isolation_declared":True,"loss_finite_contract":True,"optimizer_complete":True,"checkpoint_non_executable":True,"analytic_provider_required":kind=="hybrid-analytic-residual","training_calls":0}
 files={"trainer_adapter_spec.json":_bytes(spec),"compile_report.json":_bytes(report),"status.json":_bytes(spec["status"])};temp=output.with_name(output.name+f".tmp-{spec_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  out_manifest={"schema_version":"worldmodel-trainer-adapter-spec-manifest/1.0","trainer_spec_id":spec_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(out_manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_trainer_adapter_spec(output)
def inspect_trainer_adapter_spec(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-trainer-adapter-spec-manifest/1.0","trainer_spec_id","trainer spec");s=_load(p/"trainer_adapter_spec.json","trainer spec");status=_load(p/"status.json","trainer status");report=_load(p/"compile_report.json","compile report")
 if s.get("trainer_spec_id")!=m["trainer_spec_id"] or s.get("authority")!=FALSE_AUTHORITY or status!=s.get("status") or status.get("execution_available") is not False or status.get("framework_bound") is not False or any(status.get(x) for x in FALSE_AUTHORITY) or report.get("training_calls")!=0:raise ContractValidationError("trainer spec status or authority invalid")
 if s["recipe"]["id"]=="hybrid-analytic-residual" and not s.get("analytic_provider") or s["recipe"]["id"]=="learned-physical-transition" and s.get("analytic_provider") is not None:raise ContractValidationError("trainer analytic composition invalid")
 return {"trainer_spec_id":m["trainer_spec_id"],"manifest_sha256":mh,"recipe":s["recipe"],"analytic_provider_bound":s["analytic_provider"] is not None,"status":dict(status)}
__all__=["compile_trainer_adapter_spec","inspect_trainer_adapter_spec"]
