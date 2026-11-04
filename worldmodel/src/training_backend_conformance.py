"""Conform and bind a capability-only training backend to a compiled job."""
from __future__ import annotations
import hashlib,json,math,re,shutil,subprocess,sys
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
ROOT=Path(__file__).resolve().parents[1]
FALSE_AUTHORITY={"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
def _bytes(v:Any)->bytes:return (json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def _sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _load(p:Path,label:str)->Mapping[str,Any]:
 try:v=json.loads(p.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError(f"{label} unreadable or malformed") from e
 if not isinstance(v,Mapping):raise ContractValidationError(f"{label} must be object")
 return v
def _exact(v:Any,fields:set[str],label:str)->Mapping[str,Any]:
 if not isinstance(v,Mapping) or set(v)!=fields:raise ContractValidationError(f"{label} fields differ")
 return v
def _job(package:Path)->tuple[Mapping[str,Any],str]:
 package=package.resolve();manifest=_load(package/"artifact_manifest.json","job manifest")
 if set(manifest)!={"schema_version","job_id","files"} or manifest["schema_version"]!="worldmodel-training-job-manifest/1.0" or not isinstance(manifest["files"],Mapping):raise ContractValidationError("job manifest invalid")
 for name,digest in manifest["files"].items():
  if not isinstance(name,str) or Path(name).name!=name or not re.fullmatch(r"[0-9a-f]{64}",str(digest)) or not (package/name).is_file() or _sha(package/name)!=digest:raise ContractValidationError("job artifact mismatch")
 job=_load(package/"resolved_training_job.json","resolved job")
 if job.get("job_id")!=manifest["job_id"] or job.get("status")!={"evaluated":False,"execution_authorized":False,"hardware_approved":False,"planned":True,"simulation_eligible":False,"trained":False,"validated":True}:raise ContractValidationError("job status or identity invalid")
 return job,_sha(package/"artifact_manifest.json")
def _manifest(path:Path)->tuple[Mapping[str,Any],Path]:
 m=_load(path,"backend manifest");_exact(m,{"schema_version","backend","executable","capabilities","limits","authority"},"backend manifest")
 if m["schema_version"]!="worldmodel-training-backend-manifest/1.0":raise ContractValidationError("backend schema unsupported")
 b=_exact(m["backend"],{"id","version","provider","transport","protocol"},"backend");e=_exact(m["executable"],{"path","sha256"},"executable");c=_exact(m["capabilities"],{"recipes","compute_profiles","phases","checkpoint_format","resume_supported","finite_metrics_required","execution_available"},"capabilities");limits=_exact(m["limits"],{"describe_timeout_seconds","maximum_memory_gb","maximum_wall_hours"},"limits")
 if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}",str(b["id"])) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",str(b["version"])) or not isinstance(b["provider"],str) or not b["provider"] or b["transport"]!="local-python-process" or b["protocol"]!="stdio-json-lines/1.0":raise ContractValidationError("backend declaration invalid")
 if not isinstance(e["path"],str) or not re.fullmatch(r"[0-9a-f]{64}",str(e["sha256"])):raise ContractValidationError("backend executable reference invalid")
 executable=(path.parent/Path(e["path"])).resolve()
 if not executable.is_file() or _sha(executable)!=e["sha256"]:raise ContractValidationError("backend executable hash mismatch")
 recipes=c["recipes"]
 if not isinstance(recipes,list) or not recipes or any(not isinstance(x,Mapping) or set(x)!={"id","version"} or not isinstance(x["id"],str) or not isinstance(x["version"],str) for x in recipes) or len({(x["id"],x["version"]) for x in recipes})!=len(recipes):raise ContractValidationError("backend recipes invalid")
 if c["compute_profiles"] not in (["cpu"],["cpu","single-gpu"],["cpu","single-gpu","multi-gpu"]) or c["phases"]!=["fit","selection","calibration"] or not isinstance(c["checkpoint_format"],str) or not c["checkpoint_format"] or c["resume_supported"] is not True or c["finite_metrics_required"] is not True or c["execution_available"] is not False:raise ContractValidationError("backend capabilities invalid")
 if m["authority"]!=FALSE_AUTHORITY:raise ContractValidationError("backend authority invalid")
 for k in ("describe_timeout_seconds","maximum_memory_gb","maximum_wall_hours"):
  if not isinstance(limits[k],(int,float)) or isinstance(limits[k],bool) or not math.isfinite(limits[k]) or limits[k]<=0:raise ContractValidationError("backend limits invalid")
 if limits["describe_timeout_seconds"]>30:raise ContractValidationError("backend describe timeout too large")
 return m,executable
def bind_training_backend(job_package:Path,backend_manifest:Path,output_directory:Path)->dict[str,Any]:
 job,job_manifest_hash=_job(job_package);manifest_path=backend_manifest.resolve();backend,executable=_manifest(manifest_path);output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("binding output escapes workspace")
 if output.exists():raise ContractValidationError("binding output already exists")
 try:process=subprocess.run([sys.executable,"-I",str(executable),"--describe"],cwd=manifest_path.parent,capture_output=True,text=True,timeout=backend["limits"]["describe_timeout_seconds"],check=False)
 except subprocess.TimeoutExpired as e:raise ContractValidationError("backend describe timed out") from e
 if process.returncode!=0 or process.stderr or len(process.stdout.splitlines())!=1:raise ContractValidationError("backend describe process failed or emitted extra output")
 try:description=json.loads(process.stdout)
 except json.JSONDecodeError as e:raise ContractValidationError("backend description malformed") from e
 expected={"schema_version":"worldmodel-training-backend-description/1.0","backend_id":backend["backend"]["id"],"backend_version":backend["backend"]["version"],"protocol":backend["backend"]["protocol"],"recipes":backend["capabilities"]["recipes"],"compute_profiles":backend["capabilities"]["compute_profiles"],"phases":backend["capabilities"]["phases"],"checkpoint_format":backend["capabilities"]["checkpoint_format"],"resume_supported":True,"finite_metrics_required":True,"authority":FALSE_AUTHORITY,"execution_available":False}
 if description!=expected:raise ContractValidationError("backend description differs from manifest")
 selected=(job["recipe"]["id"],job["recipe"]["version"]);supported={(x["id"],x["version"]) for x in description["recipes"]};profile=job["execution"]["compute_profile"]
 if selected not in supported or profile not in description["compute_profiles"] or set(description["phases"])!={"fit","selection","calibration"}:raise ContractValidationError("backend does not support job recipe, profile, or phases")
 if job["resources"]["estimated_peak_memory_gb"]>backend["limits"]["maximum_memory_gb"] or job["resources"]["estimated_compute_hours"]>backend["limits"]["maximum_wall_hours"]:raise ContractValidationError("backend resource envelope insufficient")
 scientific={"schema_version":"worldmodel-training-backend-binding/1.0","job_id":job["job_id"],"job_manifest_sha256":job_manifest_hash,"backend_manifest_sha256":_sha(manifest_path),"backend_executable_sha256":_sha(executable),"backend":backend["backend"],"capabilities":backend["capabilities"],"selected_recipe":{"id":selected[0],"version":selected[1]},"compute_profile":profile,"description_sha256":hashlib.sha256(_bytes(description)).hexdigest(),"authority":FALSE_AUTHORITY}
 binding_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];binding={**scientific,"binding_id":binding_id};status={"conformant":True,"bound":True,"execution_available":False,**FALSE_AUTHORITY}
 report={"schema_version":"worldmodel-training-backend-conformance/1.0","binding_id":binding_id,"executable_hash_verified":True,"process_isolated_describe":True,"manifest_description_equal":True,"recipe_supported":True,"profile_supported":True,"phase_set_complete":True,"checkpoint_resume_supported":True,"resource_envelope_sufficient":True,"training_calls":0}
 files={"resolved_backend_binding.json":binding,"conformance_report.json":report,"status.json":status};temp=output.with_name(output.name+f".tmp-{binding_id}")
 if temp.exists():raise ContractValidationError("temporary binding output exists")
 try:
  temp.mkdir(parents=True)
  for name,value in files.items():(temp/name).write_bytes(_bytes(value))
  artifact={"schema_version":"worldmodel-training-backend-binding-manifest/1.0","binding_id":binding_id,"files":{name:_sha(temp/name) for name in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(artifact));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return {"binding_id":binding_id,"output":str(output),"artifact_count":4,"status":status}
__all__=["bind_training_backend"]
