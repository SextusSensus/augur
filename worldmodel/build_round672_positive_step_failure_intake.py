from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from src.round672_development_training_runner import initialized_model
from src.round672_development_training_execution import parameter_digest
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=ROOT/"specs/round672_gate6_positive_step_failure_intake.json";policy=json.loads(p.read_text())
 if policy.get("status")!="frozen-for-failure-intake":raise ValueError("failure policy differs")
 for key in ("authorization","output_receipt","registry_receipt","metrics"):
  if sha(ROOT/policy[key]["path"])!=policy[key]["sha256"]:raise ValueError(f"{key} custody differs")
 auth=json.loads((ROOT/policy["authorization"]["path"]).read_text());out=json.loads((ROOT/policy["output_receipt"]["path"]).read_text());reg=json.loads((ROOT/policy["registry_receipt"]["path"]).read_text())
 if auth["authorization_id"]!=policy["authorization"]["authorization_id"] or out!=reg or out["run_id"]!=policy["run_id"]:raise ValueError("authorization consumption differs")
 rows=[json.loads(x) for x in (ROOT/policy["metrics"]["path"]).read_text().splitlines() if x]
 if len(rows)!=1 or rows[0]["step"]!=1 or not all(math.isfinite(float(rows[0][k])) for k in ("loss","gradient_norm","learning_rate")):raise ValueError("positive-step metric differs")
 initial=parameter_digest(initialized_model(auth["runs"][policy["run_id"]]["seed"]))
 if initial!=policy["initial_parameter_digest"] or rows[0]["parameter_digest"]==initial:raise ValueError("positive parameter update not proven")
 output=(ROOT/auth["runs"][policy["run_id"]]["output"]);checkpoints=output/"checkpoints"
 if (output/"result.json").exists() or checkpoints.exists():raise ValueError("unexpected terminal result or checkpoint")
 result={"schema":"worldmodel.round672.positive-step-failure-certificate.v1","round":672,"gate":6,"status":policy["required_verdict"],"authorization_id":auth["authorization_id"],"consumption_id":out["consumption_id"],"run_id":policy["run_id"],"seed":auth["runs"][policy["run_id"]]["seed"],"authorized_steps":auth["runs"][policy["run_id"]]["steps"],"completed_optimizer_steps":1,"failed_before_optimizer_step":2,"first_step":rows[0],"initial_parameter_digest":initial,"parameter_changed":True,"checkpoint_count":0,"terminal_result_absent":True,"failure":policy["failure"],"retry_allowed":False,"remaining_round672_runs_allowed":False,"new_round_required":True,"external_seed_committed":False,"targets_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"progress_change_allowed":False};result["failure_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();outpath=ROOT/"data/round-672-positive-step-training-failure.json";outpath.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
