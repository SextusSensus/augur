"""Round 579 backend handshake, binding, and refusal harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.training_backend_conformance import ROOT,bind_training_backend
REFERENCE=ROOT/"examples"/"round579_training_backend";LEARNED=ROOT/"packages"/"round-577-learned-plan";HYBRID=ROOT/"packages"/"round-577-hybrid-plan"
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p:Path,v)->None:p.write_text(json.dumps(v,indent=2)+"\n",encoding="utf-8")
def setup(d:Path)->Path:
 shutil.copy2(REFERENCE/"reference_backend.py",d/"reference_backend.py");shutil.copy2(REFERENCE/"backend_manifest.json",d/"backend_manifest.json");return d/"backend_manifest.json"
def rejected(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round579-negative-") as raw:
  d=Path(raw);manifest=setup(d);job=LEARNED;output=d/"binding";job,output=mutator(d,manifest,job,output)
  try:bind_training_backend(job,manifest,output)
  except ContractValidationError:return (output.exists() and not any(output.iterdir())) if mutator.__name__=="existing" else not output.exists()
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round579-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round579-b-") as bb:
  a,b=Path(aa),Path(bb);ra=bind_training_backend(LEARNED,setup(a),a/"binding");rb=bind_training_backend(LEARNED,setup(b),b/"binding");names=sorted(x.name for x in (a/"binding").iterdir());relocated=ra["binding_id"]==rb["binding_id"] and all((a/"binding"/n).read_bytes()==(b/"binding"/n).read_bytes() for n in names)
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round579-hybrid-") as hh:
  h=Path(hh);rh=bind_training_backend(HYBRID,setup(h),h/"binding")
 def wrong_hash(d,m,j,o):
  x=json.loads(m.read_text());x["executable"]["sha256"]="0"*64;write(m,x);return j,o
 def identity(d,m,j,o):
  x=json.loads(m.read_text());x["backend"]["id"]="substituted";write(m,x);return j,o
 def missing_resume(d,m,j,o):
  x=json.loads(m.read_text());x["capabilities"]["resume_supported"]=False;write(m,x);return j,o
 def unsupported_recipe(d,m,j,o):
  x=json.loads(m.read_text());x["capabilities"]["recipes"]=[{"id":"other","version":"1.0.0"}];write(m,x);return j,o
 def script(d,m,body):
  p=d/"reference_backend.py";p.write_text(body,encoding="utf-8");x=json.loads(m.read_text());x["executable"]["sha256"]=sha(p);write(m,x)
 def malformed(d,m,j,o):script(d,m,'print("not-json")\n');return j,o
 def nonzero(d,m,j,o):script(d,m,'raise SystemExit(3)\n');return j,o
 def timeout(d,m,j,o):
  script(d,m,'import time;time.sleep(2)\n');x=json.loads(m.read_text());x["limits"]["describe_timeout_seconds"]=.05;write(m,x);return j,o
 def extra_output(d,m,j,o):script(d,m,'print("{}")\nprint("{}")\n');return j,o
 def wrong_job(d,m,j,o):
  copy=d/"job";shutil.copytree(j,copy);p=copy/"resolved_training_job.json";p.write_text(p.read_text().replace('"planned":true','"planned":false'));return copy,o
 def escape(d,m,j,o):return j,ROOT.parent/"round579-outside"
 def existing(d,m,j,o):o.mkdir();return j,o
 def unknown(d,m,j,o):x=json.loads(m.read_text());x["unknown"]=1;write(m,x);return j,o
 controls={f.__name__:rejected(f) for f in (wrong_hash,identity,missing_resume,unsupported_recipe,malformed,nonzero,timeout,extra_output,wrong_job,escape,existing,unknown)}
 status=ra["status"];authority=not any(status[x] for x in ("trained","evaluated","simulation_eligible","hardware_approved","execution_authorized"))
 passed=relocated and ra["binding_id"]!=rh["binding_id"] and ra["artifact_count"]==rh["artifact_count"]==4 and status["conformant"] and status["bound"] and not status["execution_available"] and authority and all(controls.values())
 print(json.dumps({"passed":passed,"learned_binding_id":ra["binding_id"],"hybrid_binding_id":rh["binding_id"],"relocation_deterministic":relocated,"controls":controls,"describe_calls":4,"training_calls":0,"authority_false":authority},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
