"""Round 580 fit-envelope lineage, isolation, lease, and tamper harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.fit_execution_envelope import inspect_fit_execution,prepare_fit_execution
from src.training_worker_protocol import ROOT,claim_training_run,initialize_training_run
JOB=ROOT/"packages"/"round-577-learned-plan";BINDING=ROOT/"packages"/"round-579-learned-backend-binding";DATA=ROOT/"examples"/"round577_training_job"/"transitions.jsonl"
def active(base:Path,worker:str="worker-a")->Path:
 run=base/"run";initialize_training_run(JOB,run);claim_training_run(run,worker,1,10);return run
def rejected(mutator)->bool:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round580-negative-") as raw:
  d=Path(raw);run=active(d);job,binding,data,worker,tick,out=JOB,BINDING,DATA,"worker-a",2,d/"out"
  job,binding,run,data,worker,tick,out=mutator(d,job,binding,run,data,worker,tick,out)
  try:prepare_fit_execution(job,binding,run,worker,tick,data,out)
  except ContractValidationError:return not out.exists() or (out.is_dir() and not any(out.iterdir()))
  return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round580-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round580-b-") as bb:
  a,b=Path(aa),Path(bb);ra=prepare_fit_execution(JOB,BINDING,active(a),"worker-a",2,DATA,a/"out");rb=prepare_fit_execution(JOB,BINDING,active(b),"worker-a",2,DATA,b/"out")
  names=sorted(p.name for p in (a/"out").iterdir());relocated=ra["envelope_id"]==rb["envelope_id"] and all((a/"out"/n).read_bytes()==(b/"out"/n).read_bytes() for n in names)
  fit=(a/"out"/"fit_rows.jsonl").read_text();isolation=ra["fit_row_count"]==4 and ra["withheld_rows"]==6 and '"role":"train"' in fit and all(f'"role":"{x}"' not in fit for x in ("validation","calibration","test"))
  tampered=a/"tampered";shutil.copytree(a/"out",tampered);p=tampered/"fit_rows.jsonl";p.write_bytes(p.read_bytes()+b'{}\n')
  try:inspect_fit_execution(tampered);tamper=False
  except ContractValidationError:tamper=True
 def wrong_job(d,j,b,r,data,w,t,o):
  x=d/"job";shutil.copytree(j,x);p=x/"resolved_training_job.json";p.write_text(p.read_text().replace(j.name,"changed"),encoding="utf-8");return x,b,r,data,w,t,o
 def wrong_binding(d,j,b,r,data,w,t,o):
  x=d/"binding";shutil.copytree(b,x);p=x/"resolved_backend_binding.json";p.write_text(p.read_text().replace('"job_id":"aef316775e1382cb"','"job_id":"0000000000000000"'),encoding="utf-8");return j,x,r,data,w,t,o
 def wrong_dataset(d,j,b,r,data,w,t,o):
  x=d/"data.jsonl";x.write_bytes(data.read_bytes()+b"\n");return j,b,r,x,w,t,o
 def nonowner(d,j,b,r,data,w,t,o):return j,b,r,data,"worker-b",t,o
 def stale_tick(d,j,b,r,data,w,t,o):return j,b,r,data,w,1,o
 def expired(d,j,b,r,data,w,t,o):return j,b,r,data,w,12,o
 def run_job(d,j,b,r,data,w,t,o):
  p=r/"run.json";p.write_text(p.read_text().replace('"job_id":"aef316775e1382cb"','"job_id":"0000000000000000"'),encoding="utf-8");return j,b,r,data,w,t,o
 def escape(d,j,b,r,data,w,t,o):return j,b,r,data,w,t,ROOT.parent/"round580-outside"
 def existing(d,j,b,r,data,w,t,o):o.mkdir();return j,b,r,data,w,t,o
 controls={f.__name__:rejected(f) for f in (wrong_job,wrong_binding,wrong_dataset,nonowner,stale_tick,expired,run_job,escape,existing)}
 passed=relocated and isolation and tamper and all(controls.values()) and not ra["status"]["dispatchable"] and ra["status"]["backend_calls"]==0 and not ra["status"]["trained"]
 print(json.dumps({"passed":passed,"envelope_id":ra["envelope_id"],"relocation_deterministic":relocated,"fit_role_isolated":isolation,"fit_rows":ra["fit_row_count"],"withheld_rows":ra["withheld_rows"],"tamper_rejected":tamper,"controls":controls,"backend_calls":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
