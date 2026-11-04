from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
from src.round674_development_calibration import Round674DevelopmentCalibrationError,execute
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;AUTH=ROOT/"data/round-674-development-calibration-authorization.json";OUT=ROOT/"data/round-674-development-calibration-authorization-evidence.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 auth=json.loads(AUTH.read_text());unsigned=dict(auth);identity=unsigned.pop("authorization_id");checks=[]
 def check(name,passed,detail):checks.append({"name":name,"passed":bool(passed),"detail":detail})
 check("authorization_identity",identity==hashlib.sha256(canonical(unsigned)).hexdigest(),identity);check("schema_status",auth["schema"]=="worldmodel.round674.development-calibration-authorization.v1" and auth["status"]=="authorized-one-use-before-open",auth["status"])
 for key in ("candidate","custody","evaluator","implementation","static_preflight"):check(f"{key}_custody",sha(ROOT/auth[key]["path"])==auth[key]["sha256"],auth[key]["sha256"])
 preflight=json.loads((ROOT/auth["static_preflight"]["path"]).read_text());check("preflight_identity",preflight["status"]=="pass" and preflight["evidence_identity"]==auth["static_preflight"]["evidence_identity"],preflight["evidence_identity"])
 check("population",auth["episode_count"]==63 and auth["one_step_example_count"]==8691 and auth["cell_count"]==30,[63,8691,30]);check("zero_open_state",auth["development_calibration_open_count"]==auth["protected_target_open_count"]==0,0);check("output_absent",not (ROOT/auth["output"]).exists(),"absent");check("registry_absent",not (ROOT/auth["one_use_registry"]).exists(),"absent");check("freeze_rules",auth["retry_after_open_forbidden"] and not auth["checkpoint_selection_allowed"] and not auth["weights_modified"] and not auth["raw_target_artifact_allowed"],"frozen");check("authority_closed",not auth["training_executed"] and not auth["hardware_dispatch_performed"] and not auth["deployment_approved"] and not auth["physical_execution_authorized"],"closed")
 with tempfile.TemporaryDirectory(prefix="round674-calibration-alternate-") as td:
  try:execute(ROOT,AUTH,Path(td)/"alternate.json");rejected=False
  except Round674DevelopmentCalibrationError:rejected=True
 check("alternate_output_rejected",rejected,"before open");check("probe_no_consumption",not (ROOT/auth["one_use_registry"]).exists() and not (ROOT/auth["output"]).exists(),"absent")
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round674.development-calibration-authorization-evidence.v1","round":674,"gate":3,"status":"pass" if passed==len(checks) else "fail","authorization_sha256":sha(AUTH),"authorization_id":identity,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"development_calibration_open_count":0,"protected_target_open_count":0,"calibration_execution_authorized":passed==len(checks),"progress_change_allowed":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();OUT.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
