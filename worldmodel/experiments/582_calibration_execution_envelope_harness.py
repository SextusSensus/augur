"""Round 582 calibration-only envelope harness with synthetic checkpoints."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.calibration_execution_envelope import inspect_calibration_execution,prepare_calibration_execution
from src.contracts import ContractValidationError
from src.training_worker_protocol import ROOT,checkpoint_training_run,claim_training_run,initialize_training_run
JOB=ROOT/"packages"/"round-577-learned-plan";BINDING=ROOT/"packages"/"round-579-learned-backend-binding";DATA=ROOT/"examples"/"round577_training_job"/"transitions.jsonl";FIT=b"synthetic fit fixture; not trained weights\n";SELECTED=b"synthetic selection fixture; not a selected model\n"
def active(base:Path,selection:bool=True)->Path:
 run=base/"run";initialize_training_run(JOB,run);claim_training_run(run,"worker-a",1,30)
 for tick,phase,step,body,metric in ((2,"fit",100,FIT,"synthetic_loss"),(3,"selection",200,SELECTED,"synthetic_score")):
  if phase=="selection" and not selection:break
  source=base/f"{phase}.bin";source.write_bytes(body);checkpoint_training_run(run,"worker-a",tick,phase,step,source,hashlib.sha256(body).hexdigest(),{metric:1.0})
 return run
def rejected(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round582-negative-") as raw:
  d=Path(raw);out=d/"out";args=mutator(d,JOB,BINDING,active(d),"worker-a",4,DATA,out)
  try:prepare_calibration_execution(*args)
  except ContractValidationError:return not out.exists() or (out.is_dir() and not any(out.iterdir()))
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round582-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round582-b-") as bb:
  a,b=Path(aa),Path(bb);ra=prepare_calibration_execution(JOB,BINDING,active(a),"worker-a",4,DATA,a/"out");rb=prepare_calibration_execution(JOB,BINDING,active(b),"worker-a",4,DATA,b/"out");names=sorted(p.name for p in (a/"out").iterdir());relocated=ra["envelope_id"]==rb["envelope_id"] and all((a/"out"/n).read_bytes()==(b/"out"/n).read_bytes() for n in names)
  payload=(a/"out"/"calibration_rows.jsonl").read_text();isolated=ra["calibration_row_count"]==2 and ra["withheld_rows"]==8 and '"role":"calibration"' in payload and all(f'"role":"{r}"' not in payload for r in ("train","validation","test"))
  tampered=a/"tampered";shutil.copytree(a/"out",tampered);(tampered/"selected_checkpoint.bin").write_bytes(b"substituted")
  try:inspect_calibration_execution(tampered);tamper=False
  except ContractValidationError:tamper=True
 def job(d,j,b,r,w,t,data,o):x=d/"job";shutil.copytree(j,x);(x/"resolved_training_job.json").write_bytes((x/"resolved_training_job.json").read_bytes()+b" ");return x,b,r,w,t,data,o
 def binding(d,j,b,r,w,t,data,o):x=d/"binding";shutil.copytree(b,x);(x/"resolved_backend_binding.json").write_bytes((x/"resolved_backend_binding.json").read_bytes()+b" ");return j,x,r,w,t,data,o
 def dataset(d,j,b,r,w,t,data,o):x=d/"data";x.write_bytes(data.read_bytes()+b"\n");return j,b,r,w,t,x,o
 def owner(d,j,b,r,w,t,data,o):return j,b,r,"worker-b",t,data,o
 def stale(d,j,b,r,w,t,data,o):return j,b,r,w,3,data,o
 def expired(d,j,b,r,w,t,data,o):return j,b,r,w,32,data,o
 def no_selection(d,j,b,r,w,t,data,o):return j,b,active(d/"only-fit",False),w,3,data,o
 def checkpoint(d,j,b,r,w,t,data,o):next((r/"checkpoints").glob("*selection*.bin")).write_bytes(b"tampered");return j,b,r,w,t,data,o
 def escape(d,j,b,r,w,t,data,o):return j,b,r,w,t,data,ROOT.parent/"round582-outside"
 def existing(d,j,b,r,w,t,data,o):o.mkdir();return j,b,r,w,t,data,o
 controls={f.__name__:rejected(f) for f in (job,binding,dataset,owner,stale,expired,no_selection,checkpoint,escape,existing)};s=ra["status"];passed=relocated and isolated and tamper and all(controls.values()) and ra["checkpoint_sha256"]==hashlib.sha256(SELECTED).hexdigest() and not s["dispatchable"] and not s["calibrated"] and not s["checkpoint_fixture_claimed_as_selected_model"] and s["backend_calls"]==0
 print(json.dumps({"passed":passed,"envelope_id":ra["envelope_id"],"relocation_deterministic":relocated,"calibration_only":isolated,"calibration_rows":ra["calibration_row_count"],"withheld_rows":ra["withheld_rows"],"synthetic_checkpoint":True,"tamper_rejected":tamper,"controls":controls,"backend_calls":0,"training_calls":0,"calibration_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
