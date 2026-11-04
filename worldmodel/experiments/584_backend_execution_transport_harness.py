"""Round 584 framed, bounded, conformance-only transport harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.backend_execution_transport import inspect_backend_transport_result,probe_backend_execution_transport
from src.contracts import ContractValidationError
from src.training_worker_protocol import ROOT
SOURCE=ROOT/"examples"/"round584_execution_transport";ENVELOPES={"fit":ROOT/"packages"/"round-580-fit-envelope","selection":ROOT/"packages"/"round-581-selection-envelope","calibration":ROOT/"packages"/"round-582-calibration-envelope"}
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def setup(d:Path)->Path:shutil.copytree(SOURCE,d/"driver");return d/"driver"/"driver_manifest.json"
def write(p:Path,v)->None:p.write_text(json.dumps(v,separators=(",",":"),sort_keys=True)+"\n",encoding="utf-8")
def script(d:Path,m:Path,body:str)->None:
 p=m.parent/"protocol_fixture.py";p.write_text(body,encoding="utf-8");x=json.loads(m.read_text());x["executable"]["sha256"]=sha(p);write(m,x)
def rejected(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round584-negative-") as raw:
  d=Path(raw);m=setup(d);envelope=ENVELOPES["fit"];out=d/"out";envelope,m,out=mutator(d,envelope,m,out)
  try:probe_backend_execution_transport(envelope,m,out)
  except ContractValidationError:return not out.exists() or (out.is_dir() and not any(out.iterdir()))
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round584-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round584-b-") as bb:
  a,b=Path(aa),Path(bb);ma,mb=setup(a),setup(b);results={phase:probe_backend_execution_transport(env,ma,a/phase) for phase,env in ENVELOPES.items()};other=probe_backend_execution_transport(ENVELOPES["fit"],mb,b/"fit");names=sorted(p.name for p in (a/"fit").iterdir());relocated=results["fit"]["invocation_id"]==other["invocation_id"] and all((a/"fit"/n).read_bytes()==(b/"fit"/n).read_bytes() for n in names)
  tampered=a/"tampered";shutil.copytree(a/"fit",tampered);(tampered/"synthetic_artifact.bin").write_bytes(b"substituted")
  try:inspect_backend_transport_result(tampered);tamper=False
  except ContractValidationError:tamper=True
  def wrong_hash(d,e,m,o):x=json.loads(m.read_text());x["executable"]["sha256"]="0"*64;write(m,x);return e,m,o
  def identity(d,e,m,o):x=json.loads(m.read_text());x["driver"]["backend_id"]="other";write(m,x);return e,m,o
  def malformed(d,e,m,o):script(d,m,'print("not-json")\n');return e,m,o
  def extra(d,e,m,o):script(d,m,'print("{}")\nprint("{}")\nprint("{}")\n');return e,m,o
  def stderr(d,e,m,o):script(d,m,'import sys;print("bad",file=sys.stderr)\n');return e,m,o
  def nonzero(d,e,m,o):script(d,m,'raise SystemExit(3)\n');return e,m,o
  def timeout(d,e,m,o):script(d,m,'import time;time.sleep(2)\n');x=json.loads(m.read_text());x["limits"]["timeout_seconds"]=1;write(m,x);return e,m,o
  def nonzero_work(d,e,m,o):
   body='import json,sys\nc=json.loads(sys.stdin.readline())\na={"schema_version":"worldmodel-backend-execution-event/1.0","kind":"accepted","invocation_id":c["invocation_id"],"phase":c["phase"],"mode":"protocol-conformance-only","authority":c["authority"]}\nb={**a,"kind":"completed","artifact":{"base64":"e30K","sha256":"ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356","size_bytes":3,"format":"synthetic-json-fixture/1.0"},"metrics":{"protocol_fixture":1.0},"training_examples_consumed":1,"model_updates":1}\nprint(json.dumps(a));print(json.dumps(b))\n';script(d,m,body);return e,m,o
  def envelope(d,e,m,o):x=d/"envelope";shutil.copytree(e,x);(x/"fit_rows.jsonl").write_bytes((x/"fit_rows.jsonl").read_bytes()+b"{}");return x,m,o
  def oversized(d,e,m,o):x=json.loads(m.read_text());x["limits"]["maximum_payload_bytes"]=1;write(m,x);return e,m,o
  def escape(d,e,m,o):return e,m,ROOT.parent/"round584-outside"
  def existing(d,e,m,o):o.mkdir();return e,m,o
  controls={f.__name__:rejected(f) for f in (wrong_hash,identity,malformed,extra,stderr,nonzero,timeout,nonzero_work,envelope,oversized,escape,existing)};statuses=[x["status"] for x in results.values()];passed=relocated and tamper and set(results)==set(ENVELOPES) and len({x["invocation_id"] for x in results.values()})==3 and all(s["transport_process_calls"]==1 and s["backend_execution_calls"]==s["training_calls"]==0 and not s["execution_available"] and s["artifact_is_synthetic_fixture"] for s in statuses) and all(controls.values())
  print(json.dumps({"passed":passed,"invocations":{p:r["invocation_id"] for p,r in results.items()},"three_phase_transport":True,"relocation_deterministic":relocated,"tamper_rejected":tamper,"controls":controls,"transport_process_calls":4,"backend_execution_calls":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
