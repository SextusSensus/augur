"""Framed transport fixture: validates bytes and emits a synthetic artifact; never trains."""
from __future__ import annotations
import base64,hashlib,json,sys
FALSE={"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
def canonical(v):return (json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def main()->int:
 if sys.argv[1:]!=["--protocol-conformance-only"]:return 64
 line=sys.stdin.buffer.readline()
 if not line or sys.stdin.buffer.read(1):return 65
 try:command=json.loads(line)
 except json.JSONDecodeError:return 66
 expected={"schema_version","invocation_id","mode","phase","envelope_id","envelope_manifest_sha256","payload","checkpoint","authority"}
 if not isinstance(command,dict) or set(command)!=expected or command["schema_version"]!="worldmodel-backend-execution-command/1.0" or command["mode"]!="protocol-conformance-only" or command["authority"]!=FALSE:return 67
 try:payload=base64.b64decode(command["payload"]["base64"],validate=True)
 except Exception:return 68
 if hashlib.sha256(payload).hexdigest()!=command["payload"]["sha256"] or len(payload)!=command["payload"]["size_bytes"]:return 69
 checkpoint=command["checkpoint"]
 if checkpoint is not None:
  try:prior=base64.b64decode(checkpoint["base64"],validate=True)
  except Exception:return 70
  if hashlib.sha256(prior).hexdigest()!=checkpoint["sha256"] or len(prior)!=checkpoint["size_bytes"]:return 71
 artifact=canonical({"fixture":True,"invocation_id":command["invocation_id"],"model_updates":0,"phase":command["phase"],"training_examples_consumed":0})
 accepted={"schema_version":"worldmodel-backend-execution-event/1.0","kind":"accepted","invocation_id":command["invocation_id"],"phase":command["phase"],"mode":"protocol-conformance-only","authority":FALSE}
 completed={"schema_version":"worldmodel-backend-execution-event/1.0","kind":"completed","invocation_id":command["invocation_id"],"phase":command["phase"],"mode":"protocol-conformance-only","artifact":{"base64":base64.b64encode(artifact).decode(),"sha256":hashlib.sha256(artifact).hexdigest(),"size_bytes":len(artifact),"format":"synthetic-json-fixture/1.0"},"metrics":{"protocol_fixture":1.0},"training_examples_consumed":0,"model_updates":0,"authority":FALSE}
 sys.stdout.buffer.write(canonical(accepted)+canonical(completed));return 0
if __name__=="__main__":raise SystemExit(main())
