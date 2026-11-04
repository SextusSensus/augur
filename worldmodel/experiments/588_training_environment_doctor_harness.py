"""Round 588 deterministic environment admission and blocked-report harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.training_environment_doctor import assess_training_environment,inspect_training_environment_assessment
from src.training_worker_protocol import ROOT
SNAPSHOT=ROOT/"packages"/"round-588-local-environment-snapshot.json";LEARNED=ROOT/"packages"/"round-587-learned-training-launch";HYBRID=ROOT/"packages"/"round-587-hybrid-training-launch"
def rejected(call)->bool:
 try:call()
 except ContractValidationError:return True
 return False
def snapshot(base:Path,name:str,change)->Path:
 p=base/f"{name}.json";x=json.loads(SNAPSHOT.read_text());change(x);p.write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n");return p
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round588-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round588-b-") as bb:
  a,b=Path(aa),Path(bb);la=assess_training_environment(LEARNED,SNAPSHOT,a/"learned");lb=assess_training_environment(LEARNED,SNAPSHOT,b/"learned");ha=assess_training_environment(HYBRID,SNAPSHOT,a/"hybrid");deterministic=la["assessment_id"]==lb["assessment_id"] and all((a/"learned"/n.name).read_bytes()==(b/"learned"/n.name).read_bytes() for n in (a/"learned").iterdir());ready=la["ready_for_user_confirmed_fit"] and ha["ready_for_user_confirmed_fit"] and not la["failed_checks"] and not ha["failed_checks"]
  blocked={}
  cases={"memory":lambda x:x["compute"].update(memory_available_bytes=1),"disk":lambda x:x["compute"].update(disk_free_bytes=1),"cpu":lambda x:x["compute"].update(logical_cpu_count=0),"python":lambda x:x["runtime"].update(python_version="3.9.9"),"pytorch":lambda x:x["framework"].update(torch_version="1.13.0"),"safetensors":lambda x:x["framework"].update(safetensors_version="0.3.0"),"determinism":lambda x:x["framework"].update(deterministic_algorithms_supported=False)}
  for name,change in cases.items():r=assess_training_environment(LEARNED,snapshot(a,name,change),a/f"blocked-{name}");blocked[name]=not r["ready_for_user_confirmed_fit"] and name in r["failed_checks"]
  malformed=snapshot(a,"malformed",lambda x:x.update(unknown=1));invalid=snapshot(a,"invalid",lambda x:x["compute"].update(memory_available_bytes=-1));controls={"unknown_snapshot_field":rejected(lambda:assess_training_environment(LEARNED,malformed,a/"malformed-out")),"negative_snapshot_value":rejected(lambda:assess_training_environment(LEARNED,invalid,a/"invalid-out"))}
  launch=a/"launch-tamper";shutil.copytree(LEARNED,launch);(launch/"training_launch.json").write_bytes((launch/"training_launch.json").read_bytes()+b" ");controls["launch_tamper"]=rejected(lambda:assess_training_environment(launch,SNAPSHOT,a/"launch-out"));report=a/"report-tamper";shutil.copytree(a/"learned",report);(report/"assessment.json").write_bytes((report/"assessment.json").read_bytes()+b" ");controls["report_tamper"]=rejected(lambda:inspect_training_environment_assessment(report));controls["path_escape"]=rejected(lambda:assess_training_environment(LEARNED,SNAPSHOT,ROOT.parent/"round588-outside"));existing=a/"existing";existing.mkdir();controls["existing_output"]=rejected(lambda:assess_training_environment(LEARNED,SNAPSHOT,existing))
  zero=all(la["status"][x]==0 for x in ("dataset_rows_consumed","forward_calls","backward_calls","optimizer_steps","training_calls")) and not la["status"]["training_authorized"] and not la["status"]["execution_started"];passed=deterministic and ready and all(blocked.values()) and all(controls.values()) and zero
  print(json.dumps({"passed":passed,"learned_assessment_id":la["assessment_id"],"hybrid_assessment_id":ha["assessment_id"],"both_ready":ready,"deterministic_same_snapshot":deterministic,"blocked_checks":blocked,"controls":controls,"training_authorized":False,"dataset_rows_consumed":0,"forward_calls":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
