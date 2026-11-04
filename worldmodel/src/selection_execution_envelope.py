"""Prepare validation-only model-selection input from a synthetic or real fit checkpoint."""
from __future__ import annotations
import hashlib,json,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_rows,_sha
from .training_worker_protocol import ROOT,inspect_training_run

WITHHELD=("train","calibration","test")
def prepare_selection_execution(job_package:Path,binding_package:Path,run_directory:Path,worker_id:str,current_tick:int,dataset_path:Path,output_directory:Path)->dict[str,Any]:
 jm,jmh=_package(job_package,"worldmodel-training-job-manifest/1.0","job_id","job");bm,bmh=_package(binding_package,"worldmodel-training-backend-binding-manifest/1.0","binding_id","binding")
 job=_load(job_package.resolve()/"resolved_training_job.json","job");binding=_load(binding_package.resolve()/"resolved_backend_binding.json","binding");inspection=inspect_training_run(run_directory);run=inspection["state"]
 if jm["job_id"]!=job.get("job_id") or bm["binding_id"]!=binding.get("binding_id") or binding.get("job_id")!=job.get("job_id") or binding.get("job_manifest_sha256")!=jmh:raise ContractValidationError("job and binding lineage differ")
 selected={"id":job["recipe"]["id"],"version":job["recipe"]["version"]}
 if binding.get("selected_recipe")!=selected or binding.get("authority")!=FALSE_AUTHORITY:raise ContractValidationError("binding recipe or authority invalid")
 if run.get("job_id")!=job["job_id"] or run.get("job_manifest_sha256")!=jmh or run.get("status")!="running" or run.get("owner_worker_id")!=worker_id:raise ContractValidationError("run lineage or ownership invalid")
 if not isinstance(current_tick,int) or current_tick<=run["last_tick"] or current_tick>run["lease_expires_tick"]:raise ContractValidationError("selection request tick is outside live lease")
 if run.get("last_phase")!="fit" or run.get("checkpoint_count",0)<1 or not run.get("backend_activity_observed"):raise ContractValidationError("selection requires a recorded fit-phase checkpoint")
 checkpoints=inspection["checkpoint_hashes"]
 if len(checkpoints)!=run["checkpoint_count"]:raise ContractValidationError("checkpoint count differs")
 candidates=[(name,digest) for name,digest in checkpoints.items() if re.fullmatch(r"[0-9]{6}-fit-[0-9]+-[0-9a-f]{12}\.bin",name)]
 if not candidates:raise ContractValidationError("fit checkpoint absent")
 checkpoint_name,checkpoint_hash=sorted(candidates)[-1];checkpoint_path=run_directory.resolve()/"checkpoints"/checkpoint_name
 _,roles_all=_rows(dataset_path.resolve(),job)
 validation=roles_all["validation"];payload=b"".join(_bytes(r) for r in validation);checkpoint_bytes=checkpoint_path.read_bytes()
 if hashlib.sha256(checkpoint_bytes).hexdigest()!=checkpoint_hash:raise ContractValidationError("fit checkpoint bytes differ")
 commitments={role:{"row_count":len(roles_all[role]),"sha256":hashlib.sha256(b"".join(_bytes(r) for r in roles_all[role])).hexdigest()} for role in WITHHELD}
 scientific={"schema_version":"worldmodel-selection-execution-request/1.0","job_id":job["job_id"],"job_manifest_sha256":jmh,"binding_id":binding["binding_id"],"binding_manifest_sha256":bmh,"run_id":run["run_id"],"worker_id":worker_id,"request_tick":current_tick,"lease_expires_tick":run["lease_expires_tick"],"phase":"selection","selected_recipe":selected,"candidate_checkpoint":{"file":"candidate_checkpoint.bin","source_name":checkpoint_name,"sha256":checkpoint_hash,"source_phase":"fit","source_step":run["last_step"]},"selection_payload":{"file":"selection_rows.jsonl","row_count":len(validation),"sha256":hashlib.sha256(payload).hexdigest(),"allowed_role":"validation"},"withheld_commitments":commitments,"authority":FALSE_AUTHORITY}
 envelope_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];request={**scientific,"envelope_id":envelope_id};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 status={"prepared":True,"dispatchable":bool(binding["capabilities"]["execution_available"]),"dispatched":False,"backend_calls":0,"checkpoint_fixture_claimed_as_trained":False,**FALSE_AUTHORITY}
 isolation={"schema_version":"worldmodel-selection-role-isolation/1.0","envelope_id":envelope_id,"source_row_count":sum(len(v) for v in roles_all.values()),"selection_row_count":len(validation),"selection_roles":["validation"],"withheld_roles":list(WITHHELD),"withheld_rows_materialized_in_selection_payload":0,"least_privilege":True}
 files={"selection_request.json":_bytes(request),"selection_rows.jsonl":payload,"candidate_checkpoint.bin":checkpoint_bytes,"role_isolation_report.json":_bytes(isolation),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{envelope_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-selection-execution-envelope-manifest/1.0","envelope_id":envelope_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_selection_execution(output)
def inspect_selection_execution(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-selection-execution-envelope-manifest/1.0","envelope_id","selection envelope");r=_load(p/"selection_request.json","selection request");s=_load(p/"status.json","status");report=_load(p/"role_isolation_report.json","role isolation report")
 try:rows=[json.loads(line) for line in (p/"selection_rows.jsonl").read_text(encoding="utf-8").splitlines()]
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("selection payload malformed") from e
 if any(not isinstance(row,Mapping) or row.get("role")!="validation" for row in rows):raise ContractValidationError("non-validation role leaked into selection payload")
 expected={"file":"selection_rows.jsonl","row_count":len(rows),"sha256":_sha(p/"selection_rows.jsonl"),"allowed_role":"validation"}
 if r.get("envelope_id")!=m["envelope_id"] or r.get("selection_payload")!=expected or r.get("candidate_checkpoint",{}).get("sha256")!=_sha(p/"candidate_checkpoint.bin"):raise ContractValidationError("selection payload or checkpoint commitment differs")
 if r.get("authority")!=FALSE_AUTHORITY or any(s.get(x) for x in FALSE_AUTHORITY) or s.get("dispatched") is not False or s.get("backend_calls")!=0 or s.get("checkpoint_fixture_claimed_as_trained") is not False or report.get("withheld_rows_materialized_in_selection_payload")!=0:raise ContractValidationError("selection envelope exceeded preparation authority")
 return {"envelope_id":m["envelope_id"],"manifest_sha256":mh,"selection_row_count":len(rows),"withheld_rows":sum(x["row_count"] for x in r["withheld_commitments"].values()),"checkpoint_sha256":r["candidate_checkpoint"]["sha256"],"status":dict(s)}
__all__=["prepare_selection_execution","inspect_selection_execution"]
