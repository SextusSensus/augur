"""Capability-routed compute policy with verified CPU reference behavior."""
from __future__ import annotations
import hashlib,json,platform,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
import torch
from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .contracts import ContractValidationError
FIELDS={"schema","compute_policy_id","lineage","devices","routing","authority"}
DEVICES={"cpu":{"supported":True,"required_dtype":"float64","deterministic_required":True,"reference_verification_required":True},"cuda":{"supported_if_available":True,"required_dtype":"float64","deterministic_required":True,"runtime_preflight_required":True,"current_execution_required":False}}
ROUTING={"default":"cpu","auto_policy":"verified-device-only","unavailable_device":"reject","unverified_device":"reject","distributed_training":"not-yet-supported"}
AUTHORITY={"read_only_capability_probe_permitted":True,"cpu_forward_verification_permitted":True,"accelerator_execution_permitted":False,"training_execution_permitted":False,"optimizer_steps_permitted":False,"checkpoint_writes_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
RUNTIME={"dtype":"float64","device":"cpu","job_seed":640003,"residual_component_scales":[0.01,0.02,0.05,0.05],"aleatoric_log_scale_bounds":[-9.0,3.0],"event_logits_clamp":20.0,"deterministic_algorithms":True}
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def load(path:Path)->dict[str,Any]:
    try:v=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("compute portability input is unreadable") from exc
    reject(not isinstance(v,dict),"compute portability root differs");return v
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_compute(raw:Mapping[str,Any],forward:Mapping[str,Any],lifecycle:Mapping[str,Any])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.platform-owned-compute-portability.v1" or raw.get("compute_policy_id")!="deterministic-capability-routed-compute-v1","compute portability fields differ");reject(raw.get("lineage")!={"forward_report_id":forward.get("forward_report_id"),"compiled_lifecycle_id":lifecycle.get("compiled_lifecycle_id")},"compute portability lineage differs");reject(raw.get("devices")!=DEVICES or raw.get("routing")!=ROUTING or raw.get("authority")!=AUTHORITY,"compute portability contract differs");reject(forward.get("actual_training_executed") is not False or lifecycle.get("actual_training_executed") is not False,"compute portability upstream state differs");return dict(raw)
def route_device(requested:str,capabilities:Mapping[str,Any])->str:
    reject(requested not in {"auto","cpu","cuda"},"compute device request differs")
    if requested in {"auto","cpu"}:return "cpu"
    reject(capabilities.get("cuda_available") is not True,"requested CUDA is unavailable")
    reject(capabilities.get("cuda_verified") is not True,"requested CUDA is unverified")
    return "cuda"
def compile_compute_report(raw:Mapping[str,Any],forward:Mapping[str,Any],lifecycle:Mapping[str,Any],architecture:Mapping[str,Any],tensors:Mapping[str,Any])->dict[str,Any]:
    policy=validate_compute(raw,forward,lifecycle);capabilities={"cpu_available":True,"cpu_verified":True,"cuda_built":torch.version.cuda is not None,"cuda_available":bool(torch.cuda.is_available()),"cuda_verified":False,"accelerator_allocations":0};selected=route_device("auto",capabilities);torch.use_deterministic_algorithms(True);model=BuiltinPhysicalRecurrentModel(architecture,RUNTIME);model.eval()
    with torch.no_grad():outputs=model(tensors)
    state_digest=hashlib.sha256(outputs["state_mean"].numpy().tobytes()).hexdigest();event_digest=hashlib.sha256(outputs["event_logits_mean"].numpy().tobytes()).hexdigest();reject(state_digest!=forward.get("state_mean_digest") or event_digest!=forward.get("event_logits_mean_digest"),"CPU reference behavior differs")
    report={"schema":"worldmodel.platform-owned-compute-portability-report.v1","compute_policy_id":policy["compute_policy_id"],"forward_report_id":forward["forward_report_id"],"compiled_lifecycle_id":lifecycle["compiled_lifecycle_id"],"environment":{"operating_system":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"torch":torch.__version__,"torch_cuda_build":torch.version.cuda},"capabilities":capabilities,"selected_default_device":selected,"cpu_state_digest":state_digest,"cpu_event_digest":event_digest,"cpu_reference_verified":True,"cuda_claim":"unverified-not-executed","user_device_code_required":False,"device_probe_calls":1,"cpu_forward_calls":1,"accelerator_forward_calls":0,"training_calls":0,"optimizer_steps":0,"checkpoint_writes":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};report["compute_report_id"]=hashlib.sha256(canonical(report)).hexdigest();return report
def build_compute_report(source:Path,forward_path:Path,lifecycle_path:Path,architecture_path:Path,tensors_path:Path,output:Path)->dict[str,Any]:
    report=compile_compute_report(load(source),load(forward_path),load(lifecycle_path),load(architecture_path),load(tensors_path));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"compute_report.json";artifact.write_bytes(canonical(report));manifest={"schema":"worldmodel.platform-owned-compute-portability-package.v1","compute_report_id":report["compute_report_id"],"files":{"compute_report.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_compute_report(output,source,forward_path,lifecycle_path,architecture_path,tensors_path)
def inspect_compute_report(package:Path,source:Path,forward_path:Path,lifecycle_path:Path,architecture_path:Path,tensors_path:Path)->dict[str,Any]:
    manifest,report=load(package/"artifact_manifest.json"),load(package/"compute_report.json");reject(manifest.get("schema")!="worldmodel.platform-owned-compute-portability-package.v1" or set(manifest.get("files",{}))!={"compute_report.json"} or manifest["files"]["compute_report.json"]!=sha(package/"compute_report.json"),"compute portability package differs");expected=compile_compute_report(load(source),load(forward_path),load(lifecycle_path),load(architecture_path),load(tensors_path));reject(report!=expected or manifest.get("compute_report_id")!=expected["compute_report_id"],"compute portability identity differs");return {"package":manifest,"report":report}
__all__=["build_compute_report","compile_compute_report","inspect_compute_report","route_device","validate_compute"]
