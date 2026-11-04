"""Round 581 validation-only selection envelope harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.selection_execution_envelope import inspect_selection_execution,prepare_selection_execution
from src.training_worker_protocol import ROOT,checkpoint_training_run,claim_training_run,initialize_training_run
JOB=ROOT/"packages"/"round-577-learned-plan";BINDING=ROOT/"packages"/"round-579-learned-backend-binding";DATA=ROOT/"examples"/"round577_training_job"/"transitions.jsonl";FIXTURE=b"synthetic checkpoint fixture; not trained model weights\n"
def active(base:Path,checkpoint:bool=True)->Path:
 run=base/"run";initialize_training_run(JOB,run);claim_training_run(run,"worker-a",1,20)
 if checkpoint:
  source=base/"fixture.bin";source.write_bytes(FIXTURE);checkpoint_training_run(run,"worker-a",2,"fit",100,source,hashlib.sha256(FIXTURE).hexdigest(),{"synthetic_loss":1.0})
 return run
def rejected(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round581-negative-") as raw:
  d=Path(raw);job,binding,run,data,worker,tick,out=JOB,BINDING,active(d),DATA,"worker-a",3,d/"out";args=mutator(d,job,binding,run,data,worker,tick,out)
  try:prepare_selection_execution(*args)
  except ContractValidationError:return not out.exists() or (out.is_dir() and not any(out.iterdir()))
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round581-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round581-b-") as bb:
  a,b=Path(aa),Path(bb);ra=prepare_selection_execution(JOB,BINDING,active(a),"worker-a",3,DATA,a/"out");rb=prepare_selection_execution(JOB,BINDING,active(b),"worker-a",3,DATA,b/"out")
  names=sorted(p.name for p in (a/"out").iterdir());relocated=ra["envelope_id"]==rb["envelope_id"] and all((a/"out"/n).read_bytes()==(b/"out"/n).read_bytes() for n in names)
  payload=(a/"out"/"selection_rows.jsonl").read_text();isolated=ra["selection_row_count"]==2 and ra["withheld_rows"]==8 and '"role":"validation"' in payload and all(f'"role":"{r}"' not in payload for r in ("train","calibration","test"))
  tampered=a/"tampered";shutil.copytree(a/"out",tampered);(tampered/"candidate_checkpoint.bin").write_bytes(b"substituted")
  try:inspect_selection_execution(tampered);tamper=False
  except ContractValidationError:tamper=True
 def wrong_job(d,j,b,r,data,w,t,o):
  x=d/"job";shutil.copytree(j,x);p=x/"resolved_training_job.json";p.write_bytes(p.read_bytes()+b" ");return x,b,r,w,t,data,o
 def wrong_binding(d,j,b,r,data,w,t,o):
  x=d/"binding";shutil.copytree(b,x);p=x/"resolved_backend_binding.json";p.write_bytes(p.read_bytes()+b" ");return j,x,r,w,t,data,o
 def wrong_dataset(d,j,b,r,data,w,t,o):
  x=d/"data.jsonl";x.write_bytes(data.read_bytes()+b"\n");return j,b,r,w,t,x,o
 def nonowner(d,j,b,r,data,w,t,o):return j,b,r,"worker-b",t,data,o
 def stale(d,j,b,r,data,w,t,o):return j,b,r,w,2,data,o
 def expired(d,j,b,r,data,w,t,o):return j,b,r,w,22,data,o
 def no_checkpoint(d,j,b,r,data,w,t,o):return j,b,active(d/"empty",False),w,2,data,o
 def checkpoint_tamper(d,j,b,r,data,w,t,o):next((r/"checkpoints").glob("*.bin")).write_bytes(b"tampered");return j,b,r,w,t,data,o
 def escape(d,j,b,r,data,w,t,o):return j,b,r,w,t,data,ROOT.parent/"round581-outside"
 def existing(d,j,b,r,data,w,t,o):o.mkdir();return j,b,r,w,t,data,o
 controls={f.__name__:rejected(f) for f in (wrong_job,wrong_binding,wrong_dataset,nonowner,stale,expired,no_checkpoint,checkpoint_tamper,escape,existing)}
 status=ra["status"];passed=relocated and isolated and tamper and all(controls.values()) and ra["checkpoint_sha256"]==hashlib.sha256(FIXTURE).hexdigest() and not status["dispatchable"] and not status["checkpoint_fixture_claimed_as_trained"] and status["backend_calls"]==0 and not status["trained"]
 print(json.dumps({"passed":passed,"envelope_id":ra["envelope_id"],"relocation_deterministic":relocated,"validation_only":isolated,"selection_rows":ra["selection_row_count"],"withheld_rows":ra["withheld_rows"],"synthetic_checkpoint":True,"tamper_rejected":tamper,"controls":controls,"backend_calls":0,"training_calls":0,"selection_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
