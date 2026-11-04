"""Capture and assess training-host readiness without starting training."""
from __future__ import annotations
import hashlib,importlib.metadata,json,platform,re,shutil
from pathlib import Path
from typing import Any,Mapping
import psutil,torch
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_sha
from .training_worker_protocol import ROOT
from .user_training_launch import preflight_user_training_launch

SNAPSHOT_SCHEMA="worldmodel-training-environment-snapshot/1.0"
def capture_training_environment(path:Path)->dict[str,Any]:
 target=path.resolve()
 if target.exists():raise ContractValidationError("snapshot output already exists")
 if target!=ROOT.resolve() and ROOT.resolve() not in target.parents:raise ContractValidationError("snapshot output escapes workspace")
 memory=psutil.virtual_memory();disk=shutil.disk_usage(target.parent if target.parent.exists() else ROOT);value={"schema_version":SNAPSHOT_SCHEMA,"runtime":{"python_implementation":platform.python_implementation(),"python_version":platform.python_version()},"platform":{"system":platform.system(),"release":platform.release(),"machine":platform.machine()},"compute":{"logical_cpu_count":psutil.cpu_count(logical=True),"memory_total_bytes":memory.total,"memory_available_bytes":memory.available,"disk_free_bytes":disk.free},"framework":{"torch_version":str(torch.__version__),"safetensors_version":importlib.metadata.version("safetensors"),"cuda_available":torch.cuda.is_available(),"cuda_device_count":torch.cuda.device_count(),"deterministic_algorithms_supported":hasattr(torch,"use_deterministic_algorithms")},"authority":FALSE_AUTHORITY};target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(_bytes(value));return {"path":str(target),"sha256":_sha(target),"snapshot":value}
def _snapshot(path:Path)->Mapping[str,Any]:
 s=_load(path,"environment snapshot")
 if set(s)!={"schema_version","runtime","platform","compute","framework","authority"} or s["schema_version"]!=SNAPSHOT_SCHEMA or s["authority"]!=FALSE_AUTHORITY:raise ContractValidationError("snapshot schema or authority invalid")
 if set(s["runtime"])!={"python_implementation","python_version"} or set(s["platform"])!={"system","release","machine"} or set(s["compute"])!={"logical_cpu_count","memory_total_bytes","memory_available_bytes","disk_free_bytes"} or set(s["framework"])!={"torch_version","safetensors_version","cuda_available","cuda_device_count","deterministic_algorithms_supported"}:raise ContractValidationError("snapshot fields differ")
 c=s["compute"];f=s["framework"]
 if not all(isinstance(c[x],int) and not isinstance(c[x],bool) and c[x]>=0 for x in c) or c["memory_available_bytes"]>c["memory_total_bytes"] or c["memory_total_bytes"]<=0:raise ContractValidationError("snapshot compute values invalid")
 if not isinstance(f["cuda_available"],bool) or not isinstance(f["deterministic_algorithms_supported"],bool) or not isinstance(f["cuda_device_count"],int) or f["cuda_device_count"]<0:raise ContractValidationError("snapshot framework values invalid")
 if not all(isinstance(s["runtime"][x],str) and s["runtime"][x] for x in s["runtime"]) or not all(isinstance(s["platform"][x],str) and s["platform"][x] for x in s["platform"]):raise ContractValidationError("snapshot text values invalid")
 return s
def _version(value:str)->tuple[int,int,int]:
 match=re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?",value)
 if not match:raise ContractValidationError("dependency version malformed")
 return tuple(int(x or 0) for x in match.groups())
def assess_training_environment(launch_directory:Path,snapshot_path:Path,output_directory:Path)->dict[str,Any]:
 preflight=preflight_user_training_launch(launch_directory);launch_dir=launch_directory.resolve();launch=_load(launch_dir/"training_launch.json","training launch");spec=_load(launch_dir/"trainer_adapter_spec.json","trainer spec");snapshot=_snapshot(snapshot_path.resolve());snapshot_hash=_sha(snapshot_path.resolve());c=snapshot["compute"];f=snapshot["framework"];runtime=snapshot["runtime"]
 required_memory=int(spec["resources"]["estimated_peak_memory_gb"]*1.25*1024**3);required_disk=max(1024**3,(launch_dir/"initialized_model.safetensors").stat().st_size*10);python_v=_version(runtime["python_version"]);torch_v=_version(f["torch_version"]);safe_v=_version(f["safetensors_version"])
 checks={"launch_preflight":{"passed":True,"observed":preflight["launch_id"],"required":launch["launch_id"]},"python":{"passed":python_v>=(3,10,0) and python_v<(3,14,0),"observed":runtime["python_version"],"required":">=3.10,<3.14"},"pytorch":{"passed":torch_v>=(2,0,0),"observed":f["torch_version"],"required":">=2.0"},"safetensors":{"passed":safe_v>=(0,4,0),"observed":f["safetensors_version"],"required":">=0.4"},"determinism":{"passed":f["deterministic_algorithms_supported"] is True,"observed":f["deterministic_algorithms_supported"],"required":True},"cpu":{"passed":c["logical_cpu_count"]>=1,"observed":c["logical_cpu_count"],"required":1},"memory":{"passed":c["memory_available_bytes"]>=required_memory,"observed":c["memory_available_bytes"],"required":required_memory},"disk":{"passed":c["disk_free_bytes"]>=required_disk,"observed":c["disk_free_bytes"],"required":required_disk},"device":{"passed":launch["runtime"]["device"]=="cpu","observed":launch["runtime"]["device"],"required":"cpu"}}
 ready=all(x["passed"] for x in checks.values());failed=sorted(k for k,v in checks.items() if not v["passed"]);scientific={"schema_version":"worldmodel-training-environment-assessment/1.0","launch_id":launch["launch_id"],"launch_manifest_sha256":_sha(launch_dir/"artifact_manifest.json"),"snapshot_sha256":snapshot_hash,"recipe":launch["recipe"],"checks":checks,"ready_for_user_confirmed_fit":ready,"failed_checks":failed,"authority":FALSE_AUTHORITY};assessment_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];report={**scientific,"assessment_id":assessment_id};status={"assessment_complete":True,"ready_for_user_confirmed_fit":ready,"training_authorized":False,"execution_started":False,"dataset_rows_consumed":0,"forward_calls":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0,**FALSE_AUTHORITY};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("assessment output escapes workspace")
 if output.exists():raise ContractValidationError("assessment output already exists")
 files={"assessment.json":_bytes(report),"environment_snapshot.json":_bytes(snapshot),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{assessment_id}")
 if temp.exists():raise ContractValidationError("temporary assessment output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-training-environment-assessment-manifest/1.0","assessment_id":assessment_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_training_environment_assessment(output)
def inspect_training_environment_assessment(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-training-environment-assessment-manifest/1.0","assessment_id","environment assessment");a=_load(p/"assessment.json","assessment");s=_load(p/"status.json","status");snapshot=_snapshot(p/"environment_snapshot.json")
 if a.get("assessment_id")!=m["assessment_id"] or a.get("authority")!=FALSE_AUTHORITY or s.get("ready_for_user_confirmed_fit")!=a.get("ready_for_user_confirmed_fit") or s.get("training_authorized") or s.get("execution_started") or any(s.get(x) for x in FALSE_AUTHORITY):raise ContractValidationError("assessment identity, status, or authority invalid")
 if any(s.get(x)!=0 for x in ("dataset_rows_consumed","forward_calls","backward_calls","optimizer_steps","training_calls")):raise ContractValidationError("doctor performed model work")
 return {"assessment_id":m["assessment_id"],"manifest_sha256":mh,"launch_id":a["launch_id"],"ready_for_user_confirmed_fit":a["ready_for_user_confirmed_fit"],"failed_checks":a["failed_checks"],"status":dict(s)}
__all__=["capture_training_environment","assess_training_environment","inspect_training_environment_assessment"]
