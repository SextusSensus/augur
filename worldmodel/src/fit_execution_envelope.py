"""Prepare a lease-bound, fit-only execution envelope without training a model."""
from __future__ import annotations
import hashlib,json,math,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .training_worker_protocol import ROOT,inspect_training_run

FALSE_AUTHORITY={"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
WITHHELD=("validation","calibration","test")
def _bytes(v:Any)->bytes:return (json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def _sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _load(p:Path,label:str)->Mapping[str,Any]:
 try:v=json.loads(p.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError(f"{label} unreadable or malformed") from e
 if not isinstance(v,Mapping):raise ContractValidationError(f"{label} must be object")
 return v
def _package(path:Path,schema:str,id_field:str,label:str)->tuple[Mapping[str,Any],str]:
 path=path.resolve();m=_load(path/"artifact_manifest.json",f"{label} manifest")
 if set(m)!={"schema_version",id_field,"files"} or m["schema_version"]!=schema or not isinstance(m["files"],Mapping):raise ContractValidationError(f"{label} manifest invalid")
 for name,digest in m["files"].items():
  if not isinstance(name,str) or Path(name).name!=name or not re.fullmatch(r"[0-9a-f]{64}",str(digest)) or not (path/name).is_file() or _sha(path/name)!=digest:raise ContractValidationError(f"{label} artifact mismatch")
 return m,_sha(path/"artifact_manifest.json")
def _rows(path:Path,job:Mapping[str,Any])->tuple[list[Mapping[str,Any]],dict[str,list[Mapping[str,Any]]]]:
 if not path.resolve().is_file() or _sha(path.resolve())!=job["inputs"]["dataset_artifact_sha256"]:raise ContractValidationError("dataset artifact checksum mismatch")
 fields=set(job["recipe"]["required_fields"]);roles={x:[] for x in ("train",*WITHHELD)};seen=set()
 try:lines=path.read_text(encoding="utf-8").splitlines()
 except OSError as e:raise ContractValidationError("dataset unreadable") from e
 for number,line in enumerate(lines,1):
  try:r=json.loads(line)
  except json.JSONDecodeError as e:raise ContractValidationError(f"dataset row {number} malformed") from e
  if not isinstance(r,Mapping) or set(r)!=fields or r.get("role") not in roles or not isinstance(r.get("row_id"),str) or not r["row_id"] or r["row_id"] in seen:raise ContractValidationError("dataset row identity, role, or fields invalid")
  seen.add(r["row_id"])
  for key,dimension in (("state",job["recipe"]["state_dimension"]),("action",job["recipe"]["action_dimension"]),("next_state",job["recipe"]["state_dimension"])):
   if not isinstance(r[key],list) or len(r[key])!=dimension or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in r[key]):raise ContractValidationError("dataset vector invalid")
  if not isinstance(r["contact"],bool):raise ContractValidationError("dataset contact invalid")
  roles[r["role"]].append(r)
 expected=job["data_roles"]["role_counts"]
 if {k:len(v) for k,v in roles.items()}!=expected:raise ContractValidationError("dataset role counts differ")
 return roles["train"],roles
def prepare_fit_execution(job_package:Path,binding_package:Path,run_directory:Path,worker_id:str,current_tick:int,dataset_path:Path,output_directory:Path)->dict[str,Any]:
 jm,jmh=_package(job_package,"worldmodel-training-job-manifest/1.0","job_id","job");bm,bmh=_package(binding_package,"worldmodel-training-backend-binding-manifest/1.0","binding_id","binding")
 job=_load(job_package.resolve()/"resolved_training_job.json","job");binding=_load(binding_package.resolve()/"resolved_backend_binding.json","binding");run=inspect_training_run(run_directory)["state"]
 if jm["job_id"]!=job.get("job_id") or binding.get("binding_id")!=bm["binding_id"] or binding.get("job_id")!=job.get("job_id") or binding.get("job_manifest_sha256")!=jmh:raise ContractValidationError("job and binding lineage differ")
 selected={"id":job["recipe"]["id"],"version":job["recipe"]["version"]}
 if binding.get("selected_recipe")!=selected or binding.get("authority")!=FALSE_AUTHORITY:raise ContractValidationError("binding recipe or authority invalid")
 if run.get("job_id")!=job["job_id"] or run.get("job_manifest_sha256")!=jmh or run.get("status")!="running" or run.get("owner_worker_id")!=worker_id:raise ContractValidationError("run lineage or ownership invalid")
 if not isinstance(current_tick,int) or current_tick<=run["last_tick"] or current_tick>run["lease_expires_tick"]:raise ContractValidationError("fit request tick is not within live lease")
 train,roles=_rows(dataset_path.resolve(),job);fit_bytes=b"".join(_bytes(r) for r in train)
 commitments={role:{"row_count":len(roles[role]),"sha256":hashlib.sha256(b"".join(_bytes(r) for r in roles[role])).hexdigest()} for role in WITHHELD}
 scientific={"schema_version":"worldmodel-fit-execution-request/1.0","job_id":job["job_id"],"job_manifest_sha256":jmh,"binding_id":binding["binding_id"],"binding_manifest_sha256":bmh,"run_id":run["run_id"],"worker_id":worker_id,"request_tick":current_tick,"lease_expires_tick":run["lease_expires_tick"],"phase":"fit","selected_recipe":selected,"fit_payload":{"file":"fit_rows.jsonl","row_count":len(train),"sha256":hashlib.sha256(fit_bytes).hexdigest(),"allowed_role":"train"},"withheld_commitments":commitments,"authority":FALSE_AUTHORITY}
 envelope_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];request={**scientific,"envelope_id":envelope_id};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 status={"prepared":True,"dispatchable":bool(binding["capabilities"]["execution_available"]),"dispatched":False,"backend_calls":0,**FALSE_AUTHORITY}
 isolation={"schema_version":"worldmodel-fit-role-isolation/1.0","envelope_id":envelope_id,"source_row_count":sum(len(v) for v in roles.values()),"fit_row_count":len(train),"fit_roles":["train"],"withheld_roles":list(WITHHELD),"withheld_rows_materialized_in_fit_payload":0,"least_privilege":True}
 files={"fit_request.json":_bytes(request),"fit_rows.jsonl":fit_bytes,"role_isolation_report.json":_bytes(isolation),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{envelope_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-fit-execution-envelope-manifest/1.0","envelope_id":envelope_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_fit_execution(output)
def inspect_fit_execution(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-fit-execution-envelope-manifest/1.0","envelope_id","fit envelope");r=_load(p/"fit_request.json","fit request");s=_load(p/"status.json","status");report=_load(p/"role_isolation_report.json","role isolation report")
 lines=(p/"fit_rows.jsonl").read_text(encoding="utf-8").splitlines();rows=[]
 for line in lines:
  try:row=json.loads(line)
  except json.JSONDecodeError as e:raise ContractValidationError("fit payload malformed") from e
  if not isinstance(row,Mapping) or row.get("role")!="train":raise ContractValidationError("withheld role leaked into fit payload")
  rows.append(row)
 if r.get("envelope_id")!=m["envelope_id"] or r.get("fit_payload")!={"file":"fit_rows.jsonl","row_count":len(rows),"sha256":_sha(p/"fit_rows.jsonl"),"allowed_role":"train"}:raise ContractValidationError("fit payload commitment differs")
 if r.get("authority")!=FALSE_AUTHORITY or any(s.get(x) for x in FALSE_AUTHORITY) or s.get("dispatched") is not False or s.get("backend_calls")!=0 or report.get("withheld_rows_materialized_in_fit_payload")!=0:raise ContractValidationError("fit envelope exceeded preparation authority")
 return {"envelope_id":m["envelope_id"],"manifest_sha256":mh,"fit_row_count":len(rows),"withheld_rows":sum(x["row_count"] for x in r["withheld_commitments"].values()),"status":dict(s)}
__all__=["prepare_fit_execution","inspect_fit_execution"]
