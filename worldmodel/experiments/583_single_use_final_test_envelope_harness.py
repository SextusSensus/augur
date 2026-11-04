"""Round 583 single-use final-test access and isolation harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.final_test_execution_envelope import inspect_final_test_execution,prepare_final_test_execution
from src.training_worker_protocol import ROOT,checkpoint_training_run,claim_training_run,initialize_training_run,inspect_training_run
JOB=ROOT/"packages"/"round-577-learned-plan";BINDING=ROOT/"packages"/"round-579-learned-backend-binding";DATA=ROOT/"examples"/"round577_training_job"/"transitions.jsonl";CAL=b"synthetic calibration fixture; not a calibrated model\n"
ITEMS=((2,"fit",100,b"synthetic fit fixture\n","loss"),(3,"selection",200,b"synthetic selection fixture\n","score"),(4,"calibration",300,CAL,"radius"))
def active(base:Path,through:int=3)->Path:
 run=base/"run";initialize_training_run(JOB,run);claim_training_run(run,"worker-a",1,40)
 for tick,phase,step,body,metric in ITEMS[:through]:
  source=base/f"{phase}.bin";source.write_bytes(body);checkpoint_training_run(run,"worker-a",tick,phase,step,source,hashlib.sha256(body).hexdigest(),{f"synthetic_{metric}":1.0})
 return run
def rejected(call)->bool:
 try:call()
 except ContractValidationError:return True
 return False
def negative(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round583-negative-") as raw:
  d=Path(raw);out=d/"out";args=mutator(d,JOB,BINDING,active(d),"worker-a",5,DATA,out)
  try:prepare_final_test_execution(*args)
  except ContractValidationError:return not out.exists() or (out.is_dir() and not any(out.iterdir()))
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round583-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round583-b-") as bb:
  a,b=Path(aa),Path(bb);run_a,run_b=active(a),active(b);ra=prepare_final_test_execution(JOB,BINDING,run_a,"worker-a",5,DATA,a/"out");rb=prepare_final_test_execution(JOB,BINDING,run_b,"worker-a",5,DATA,b/"out");names=sorted(p.name for p in (a/"out").iterdir());relocated=ra["envelope_id"]==rb["envelope_id"] and all((a/"out"/n).read_bytes()==(b/"out"/n).read_bytes() for n in names) and inspect_training_run(run_a)["last_event_hash"]==inspect_training_run(run_b)["last_event_hash"]
  payload=(a/"out"/"test_rows.jsonl").read_text();isolated=ra["test_row_count"]==2 and ra["withheld_rows"]==8 and '"role":"test"' in payload and all(f'"role":"{r}"' not in payload for r in ("train","validation","calibration"))
  second=rejected(lambda:prepare_final_test_execution(JOB,BINDING,run_a,"worker-a",6,DATA,a/"second"));source=a/"late.bin";source.write_bytes(b"late");late_checkpoint=rejected(lambda:checkpoint_training_run(run_a,"worker-a",6,"calibration",400,source,hashlib.sha256(b"late").hexdigest(),{"x":1.0}))
  tampered=a/"tampered";shutil.copytree(a/"out",tampered);(tampered/"calibration_checkpoint.bin").write_bytes(b"substituted");tamper=rejected(lambda:inspect_final_test_execution(tampered,run_a))
  def job(d,j,b,r,w,t,data,o):x=d/"job";shutil.copytree(j,x);(x/"resolved_training_job.json").write_bytes((x/"resolved_training_job.json").read_bytes()+b" ");return x,b,r,w,t,data,o
  def binding(d,j,b,r,w,t,data,o):x=d/"binding";shutil.copytree(b,x);(x/"resolved_backend_binding.json").write_bytes((x/"resolved_backend_binding.json").read_bytes()+b" ");return j,x,r,w,t,data,o
  def dataset(d,j,b,r,w,t,data,o):x=d/"data";x.write_bytes(data.read_bytes()+b"\n");return j,b,r,w,t,x,o
  def owner(d,j,b,r,w,t,data,o):return j,b,r,"worker-b",t,data,o
  def stale(d,j,b,r,w,t,data,o):return j,b,r,w,4,data,o
  def expired(d,j,b,r,w,t,data,o):return j,b,r,w,42,data,o
  def no_calibration(d,j,b,r,w,t,data,o):return j,b,active(d/"partial",2),w,4,data,o
  def checkpoint(d,j,b,r,w,t,data,o):next((r/"checkpoints").glob("*calibration*.bin")).write_bytes(b"tampered");return j,b,r,w,t,data,o
  def escape(d,j,b,r,w,t,data,o):return j,b,r,w,t,data,ROOT.parent/"round583-outside"
  def existing(d,j,b,r,w,t,data,o):o.mkdir();return j,b,r,w,t,data,o
  controls={f.__name__:negative(f) for f in (job,binding,dataset,owner,stale,expired,no_calibration,checkpoint,escape,existing)};state=inspect_training_run(run_a)["state"];s=ra["status"];passed=relocated and isolated and second and late_checkpoint and tamper and all(controls.values()) and state["final_test_access_claimed"] and state["final_test_envelope_id"]==ra["envelope_id"] and ra["checkpoint_sha256"]==hashlib.sha256(CAL).hexdigest() and ra["single_use_claim_verified"] and not s["dispatchable"] and s["backend_calls"]==s["evaluation_calls"]==0 and not s["evaluated"]
  print(json.dumps({"passed":passed,"envelope_id":ra["envelope_id"],"relocation_deterministic":relocated,"test_only":isolated,"test_rows":ra["test_row_count"],"withheld_rows":ra["withheld_rows"],"single_use_claim":state["final_test_access_claimed"],"second_access_rejected":second,"post_access_checkpoint_rejected":late_checkpoint,"synthetic_checkpoint":True,"tamper_rejected":tamper,"controls":controls,"backend_calls":0,"evaluation_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
