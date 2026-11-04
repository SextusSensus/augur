"""Probe a bounded backend transport without permitting model execution."""
from __future__ import annotations
import base64,hashlib,json,math,re,shutil,subprocess,sys
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_sha,inspect_fit_execution
from .selection_execution_envelope import inspect_selection_execution
from .calibration_execution_envelope import inspect_calibration_execution
from .training_worker_protocol import ROOT

PHASES={
 "fit":("worldmodel-fit-execution-envelope-manifest/1.0","fit_request.json","fit_rows.jsonl",None,inspect_fit_execution),
 "selection":("worldmodel-selection-execution-envelope-manifest/1.0","selection_request.json","selection_rows.jsonl","candidate_checkpoint.bin",inspect_selection_execution),
 "calibration":("worldmodel-calibration-execution-envelope-manifest/1.0","calibration_request.json","calibration_rows.jsonl","selected_checkpoint.bin",inspect_calibration_execution),
}
def _driver(path:Path)->tuple[Mapping[str,Any],Path,str]:
 m=_load(path,"execution driver manifest")
 if set(m)!={"schema_version","driver","executable","limits","semantics","authority"} or m["schema_version"]!="worldmodel-backend-execution-driver/1.0":raise ContractValidationError("driver manifest fields or schema differ")
 d=m["driver"];e=m["executable"];limits=m["limits"];sem=m["semantics"]
 if not isinstance(d,Mapping) or set(d)!={"id","version","backend_id","transport","protocol","mode"} or d["transport"]!="local-python-process" or d["protocol"]!="stdio-json-lines/1.0" or d["mode"]!="protocol-conformance-only":raise ContractValidationError("driver declaration invalid")
 if not all(isinstance(d[x],str) and d[x] for x in ("id","version","backend_id")):raise ContractValidationError("driver identity invalid")
 if not isinstance(e,Mapping) or set(e)!={"path","sha256"} or not re.fullmatch(r"[0-9a-f]{64}",str(e.get("sha256"))):raise ContractValidationError("driver executable invalid")
 executable=(path.parent/Path(str(e["path"]))).resolve()
 if not executable.is_file() or _sha(executable)!=e["sha256"]:raise ContractValidationError("driver executable checksum mismatch")
 if not isinstance(limits,Mapping) or set(limits)!={"timeout_seconds","maximum_payload_bytes","maximum_checkpoint_bytes","maximum_stdout_bytes"}:raise ContractValidationError("driver limits invalid")
 if not all(isinstance(limits[x],int) and not isinstance(limits[x],bool) and 0<limits[x]<=10_000_000 for x in limits) or limits["timeout_seconds"]>30:raise ContractValidationError("driver limits unsafe")
 expected={"training_examples_consumed":0,"model_updates":0,"artifact_format":"synthetic-json-fixture/1.0","execution_available":False}
 if sem!=expected or m["authority"]!=FALSE_AUTHORITY:raise ContractValidationError("driver fixture semantics or authority invalid")
 return m,executable,_sha(path)
def probe_backend_execution_transport(envelope_package:Path,driver_manifest:Path,output_directory:Path)->dict[str,Any]:
 envelope=envelope_package.resolve();phase=None
 for candidate,(schema,request_name,payload_name,checkpoint_name,inspector) in PHASES.items():
  try:manifest,manifest_hash=_package(envelope,schema,"envelope_id",f"{candidate} envelope")
  except ContractValidationError:continue
  phase=candidate;inspector(envelope);break
 if phase is None:raise ContractValidationError("unsupported or invalid phase envelope")
 schema,request_name,payload_name,checkpoint_name,_=PHASES[phase];request=_load(envelope/request_name,"phase request");driver,executable,driver_hash=_driver(driver_manifest.resolve())
 if request.get("phase")!=phase or request.get("envelope_id")!=manifest["envelope_id"] or driver["driver"]["backend_id"]!="reference-local-structured":raise ContractValidationError("phase or backend identity mismatch")
 payload=(envelope/payload_name).read_bytes();checkpoint=(envelope/checkpoint_name).read_bytes() if checkpoint_name else None;limits=driver["limits"]
 if len(payload)>limits["maximum_payload_bytes"] or checkpoint is not None and len(checkpoint)>limits["maximum_checkpoint_bytes"]:raise ContractValidationError("transport input exceeds limit")
 scientific={"schema_version":"worldmodel-backend-transport-invocation/1.0","mode":"protocol-conformance-only","phase":phase,"envelope_id":manifest["envelope_id"],"envelope_manifest_sha256":manifest_hash,"driver_manifest_sha256":driver_hash,"driver_id":driver["driver"]["id"],"driver_version":driver["driver"]["version"],"payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size_bytes":len(payload),"checkpoint_sha256":hashlib.sha256(checkpoint).hexdigest() if checkpoint is not None else None,"checkpoint_size_bytes":len(checkpoint) if checkpoint is not None else 0,"authority":FALSE_AUTHORITY}
 invocation_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];record={**scientific,"invocation_id":invocation_id}
 def blob(data:bytes)->dict[str,Any]:return {"base64":base64.b64encode(data).decode(),"sha256":hashlib.sha256(data).hexdigest(),"size_bytes":len(data)}
 command={"schema_version":"worldmodel-backend-execution-command/1.0","invocation_id":invocation_id,"mode":"protocol-conformance-only","phase":phase,"envelope_id":manifest["envelope_id"],"envelope_manifest_sha256":manifest_hash,"payload":blob(payload),"checkpoint":blob(checkpoint) if checkpoint is not None else None,"authority":FALSE_AUTHORITY}
 try:process=subprocess.run([sys.executable,"-I",str(executable),"--protocol-conformance-only"],input=_bytes(command),cwd=driver_manifest.resolve().parent,capture_output=True,timeout=limits["timeout_seconds"],check=False)
 except subprocess.TimeoutExpired as e:raise ContractValidationError("transport timed out") from e
 if process.returncode!=0 or process.stderr or len(process.stdout)>limits["maximum_stdout_bytes"]:raise ContractValidationError("transport process failed, emitted stderr, or exceeded output")
 lines=process.stdout.splitlines()
 if len(lines)!=2:raise ContractValidationError("transport must emit exactly two frames")
 try:accepted,completed=(json.loads(x) for x in lines)
 except json.JSONDecodeError as e:raise ContractValidationError("transport frame malformed") from e
 common={"schema_version":"worldmodel-backend-execution-event/1.0","invocation_id":invocation_id,"phase":phase,"mode":"protocol-conformance-only","authority":FALSE_AUTHORITY}
 if accepted!={**common,"kind":"accepted"}:raise ContractValidationError("accepted frame differs")
 if not isinstance(completed,Mapping) or set(completed)!={*common,"kind","artifact","metrics","training_examples_consumed","model_updates"} or any(completed.get(k)!=v for k,v in common.items()) or completed.get("kind")!="completed" or completed.get("training_examples_consumed")!=0 or completed.get("model_updates")!=0:raise ContractValidationError("completed frame identity or zero-work semantics differ")
 metrics=completed["metrics"]
 if not isinstance(metrics,Mapping) or metrics!={"protocol_fixture":1.0} or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in metrics.values()):raise ContractValidationError("fixture metrics invalid")
 artifact=completed["artifact"]
 if not isinstance(artifact,Mapping) or set(artifact)!={"base64","sha256","size_bytes","format"} or artifact["format"]!="synthetic-json-fixture/1.0" or not isinstance(artifact["size_bytes"],int) or artifact["size_bytes"]>limits["maximum_checkpoint_bytes"]:raise ContractValidationError("fixture artifact declaration invalid")
 try:artifact_bytes=base64.b64decode(artifact["base64"],validate=True)
 except Exception as e:raise ContractValidationError("fixture artifact encoding invalid") from e
 if len(artifact_bytes)!=artifact["size_bytes"] or hashlib.sha256(artifact_bytes).hexdigest()!=artifact["sha256"]:raise ContractValidationError("fixture artifact commitment differs")
 receipt={"schema_version":"worldmodel-backend-transport-receipt/1.0","invocation_id":invocation_id,"phase":phase,"mode":"protocol-conformance-only","accepted":True,"completed":True,"artifact_sha256":artifact["sha256"],"artifact_size_bytes":len(artifact_bytes),"artifact_format":artifact["format"],"metrics":dict(metrics),"training_examples_consumed":0,"model_updates":0,"authority":FALSE_AUTHORITY}
 status={"transport_conformant":True,"transport_process_calls":1,"backend_execution_calls":0,"training_calls":0,"execution_available":False,"artifact_is_synthetic_fixture":True,**FALSE_AUTHORITY};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 files={"invocation.json":_bytes(record),"receipt.json":_bytes(receipt),"synthetic_artifact.bin":artifact_bytes,"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{invocation_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  out_manifest={"schema_version":"worldmodel-backend-transport-result-manifest/1.0","invocation_id":invocation_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(out_manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_backend_transport_result(output)
def inspect_backend_transport_result(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-backend-transport-result-manifest/1.0","invocation_id","transport result");i=_load(p/"invocation.json","invocation");r=_load(p/"receipt.json","receipt");s=_load(p/"status.json","status")
 if i.get("invocation_id")!=m["invocation_id"] or r.get("invocation_id")!=m["invocation_id"] or r.get("artifact_sha256")!=_sha(p/"synthetic_artifact.bin"):raise ContractValidationError("transport result lineage differs")
 if r.get("training_examples_consumed")!=0 or r.get("model_updates")!=0 or r.get("authority")!=FALSE_AUTHORITY or s.get("backend_execution_calls")!=0 or s.get("training_calls")!=0 or not s.get("artifact_is_synthetic_fixture") or any(s.get(x) for x in FALSE_AUTHORITY):raise ContractValidationError("transport result exceeded conformance-only claims")
 return {"invocation_id":m["invocation_id"],"manifest_sha256":mh,"phase":i["phase"],"artifact_sha256":r["artifact_sha256"],"status":dict(s)}
__all__=["probe_backend_execution_transport","inspect_backend_transport_result"]
