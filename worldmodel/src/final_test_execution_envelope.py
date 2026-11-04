"""Prepare a single-use test-only envelope without evaluating a model."""
from __future__ import annotations
import hashlib,json,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_rows,_sha
from .training_worker_protocol import ROOT,claim_final_test_access,inspect_training_run

WITHHELD=("train","validation","calibration")
def prepare_final_test_execution(job_package:Path,binding_package:Path,run_directory:Path,worker_id:str,current_tick:int,dataset_path:Path,output_directory:Path)->dict[str,Any]:
 jm,jmh=_package(job_package,"worldmodel-training-job-manifest/1.0","job_id","job");bm,bmh=_package(binding_package,"worldmodel-training-backend-binding-manifest/1.0","binding_id","binding")
 job=_load(job_package.resolve()/"resolved_training_job.json","job");binding=_load(binding_package.resolve()/"resolved_backend_binding.json","binding");inspection=inspect_training_run(run_directory);run=inspection["state"]
 if jm["job_id"]!=job.get("job_id") or bm["binding_id"]!=binding.get("binding_id") or binding.get("job_id")!=job.get("job_id") or binding.get("job_manifest_sha256")!=jmh:raise ContractValidationError("job and binding lineage differ")
 selected={"id":job["recipe"]["id"],"version":job["recipe"]["version"]}
 if binding.get("selected_recipe")!=selected or binding.get("authority")!=FALSE_AUTHORITY:raise ContractValidationError("binding recipe or authority invalid")
 if run.get("job_id")!=job["job_id"] or run.get("job_manifest_sha256")!=jmh or run.get("status")!="running" or run.get("owner_worker_id")!=worker_id:raise ContractValidationError("run lineage or ownership invalid")
 if run.get("final_test_access_claimed"):raise ContractValidationError("final-test access already consumed")
 if not isinstance(current_tick,int) or current_tick<=run["last_tick"] or current_tick>run["lease_expires_tick"]:raise ContractValidationError("final-test tick is outside live lease")
 if run.get("last_phase")!="calibration" or run.get("checkpoint_count",0)<3:raise ContractValidationError("final test requires calibration checkpoint")
 checkpoints=inspection["checkpoint_hashes"];candidates=[(n,h) for n,h in checkpoints.items() if re.fullmatch(r"[0-9]{6}-calibration-[0-9]+-[0-9a-f]{12}\.bin",n)]
 if len(checkpoints)!=run["checkpoint_count"] or not candidates:raise ContractValidationError("calibration checkpoint absent or count differs")
 checkpoint_name,checkpoint_hash=sorted(candidates)[-1];checkpoint_bytes=(run_directory.resolve()/"checkpoints"/checkpoint_name).read_bytes()
 if hashlib.sha256(checkpoint_bytes).hexdigest()!=checkpoint_hash:raise ContractValidationError("calibration checkpoint bytes differ")
 _,roles=_rows(dataset_path.resolve(),job);test_rows=roles["test"];payload=b"".join(_bytes(r) for r in test_rows)
 commitments={role:{"row_count":len(roles[role]),"sha256":hashlib.sha256(b"".join(_bytes(r) for r in roles[role])).hexdigest()} for role in WITHHELD}
 scientific={"schema_version":"worldmodel-final-test-execution-request/1.0","job_id":job["job_id"],"job_manifest_sha256":jmh,"binding_id":binding["binding_id"],"binding_manifest_sha256":bmh,"run_id":run["run_id"],"worker_id":worker_id,"request_tick":current_tick,"lease_expires_tick":run["lease_expires_tick"],"phase":"final-test","selected_recipe":selected,"calibration_checkpoint":{"file":"calibration_checkpoint.bin","source_name":checkpoint_name,"sha256":checkpoint_hash,"source_phase":"calibration","source_step":run["last_step"]},"test_payload":{"file":"test_rows.jsonl","row_count":len(test_rows),"sha256":hashlib.sha256(payload).hexdigest(),"allowed_role":"test"},"withheld_commitments":commitments,"single_use_access_required":True,"authority":FALSE_AUTHORITY}
 envelope_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];request={**scientific,"envelope_id":envelope_id};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 status={"prepared":True,"test_access_claimed":True,"dispatchable":False,"dispatched":False,"backend_calls":0,"evaluation_calls":0,"checkpoint_fixture_claimed_as_calibrated_model":False,**FALSE_AUTHORITY}
 isolation={"schema_version":"worldmodel-final-test-role-isolation/1.0","envelope_id":envelope_id,"source_row_count":sum(len(v) for v in roles.values()),"test_row_count":len(test_rows),"test_roles":["test"],"withheld_roles":list(WITHHELD),"withheld_rows_materialized_in_test_payload":0,"least_privilege":True,"single_use":True}
 files={"final_test_request.json":_bytes(request),"test_rows.jsonl":payload,"calibration_checkpoint.bin":checkpoint_bytes,"role_isolation_report.json":_bytes(isolation),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{envelope_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-final-test-execution-envelope-manifest/1.0","envelope_id":envelope_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest))
  claim_final_test_access(run_directory,worker_id,current_tick,envelope_id)
  temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_final_test_execution(output,run_directory)
def inspect_final_test_execution(output_directory:Path,run_directory:Path|None=None)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-final-test-execution-envelope-manifest/1.0","envelope_id","final-test envelope");r=_load(p/"final_test_request.json","final-test request");s=_load(p/"status.json","status");report=_load(p/"role_isolation_report.json","role isolation report")
 try:rows=[json.loads(line) for line in (p/"test_rows.jsonl").read_text(encoding="utf-8").splitlines()]
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("test payload malformed") from e
 if any(not isinstance(row,Mapping) or row.get("role")!="test" for row in rows):raise ContractValidationError("non-test role leaked")
 expected={"file":"test_rows.jsonl","row_count":len(rows),"sha256":_sha(p/"test_rows.jsonl"),"allowed_role":"test"}
 if r.get("envelope_id")!=m["envelope_id"] or r.get("test_payload")!=expected or r.get("calibration_checkpoint",{}).get("sha256")!=_sha(p/"calibration_checkpoint.bin"):raise ContractValidationError("test payload or checkpoint commitment differs")
 if r.get("authority")!=FALSE_AUTHORITY or any(s.get(x) for x in FALSE_AUTHORITY) or s.get("evaluated") is not False or s.get("dispatched") is not False or s.get("backend_calls")!=0 or s.get("evaluation_calls")!=0 or s.get("test_access_claimed") is not True or s.get("checkpoint_fixture_claimed_as_calibrated_model") is not False or report.get("withheld_rows_materialized_in_test_payload")!=0:raise ContractValidationError("final-test envelope exceeded authority")
 if run_directory is not None:
  state=inspect_training_run(run_directory)["state"]
  if not state.get("final_test_access_claimed") or state.get("final_test_envelope_id")!=m["envelope_id"] or state.get("final_test_access_tick")!=r.get("request_tick"):raise ContractValidationError("worker single-use claim differs")
 return {"envelope_id":m["envelope_id"],"manifest_sha256":mh,"test_row_count":len(rows),"withheld_rows":sum(x["row_count"] for x in r["withheld_commitments"].values()),"checkpoint_sha256":r["calibration_checkpoint"]["sha256"],"single_use_claim_verified":run_directory is not None,"status":dict(s)}
__all__=["prepare_final_test_execution","inspect_final_test_execution"]
