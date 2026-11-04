from __future__ import annotations
import copy,hashlib,json,tempfile
from pathlib import Path
from experiments.round672_training_execution_zero_step_harness import Round672ExecutionPreflightError,audit
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round672_gate6_training_execution_zero_step_preflight.json";CERT=ROOT/"data/round-672-training-execution-zero-step-preflight.json";OUT=ROOT/"data/round-672-training-execution-zero-step-preflight-evidence.json"
def main():
 cert=json.loads(CERT.read_text());unsigned=dict(cert);receipt=unsigned.pop("execution_preflight_receipt_id");replay=audit(ROOT,POLICY);policy=json.loads(POLICY.read_text())
 checks=[{"name":"certificate_receipt","passed":receipt==hashlib.sha256(canonical(unsigned)).hexdigest(),"detail":receipt},{"name":"all_execution_checks","passed":cert["checks_passed"]==cert["checks_total"]==16,"detail":"16/16"},{"name":"deterministic_replay","passed":replay["execution_preflight_receipt_id"]==receipt,"detail":replay["execution_preflight_receipt_id"]},{"name":"execution_source_bound","passed":cert["execution_source_sha256"]==policy["execution_source"]["sha256"],"detail":cert["execution_source_sha256"]},{"name":"zero_steps","passed":cert["optimizer_steps_completed"]==0 and not cert["training_executed"],"detail":0},{"name":"no_persisted_checkpoint","passed":cert["persisted_checkpoints"]==0,"detail":0},{"name":"authority_closed","passed":not cert["hardware_dispatch_performed"] and not cert["deployment_approved"] and not cert["physical_execution_authorized"],"detail":"closed"}]
 mutation=copy.deepcopy(policy);mutation["execution_source"]["sha256"]="0"*64
 with tempfile.TemporaryDirectory(prefix="round672-execution-mutation-") as td:
  path=Path(td)/"policy.json";path.write_bytes(canonical(mutation))
  try:audit(ROOT,path);rejected=False
  except Round672ExecutionPreflightError:rejected=True
 checks.append({"name":"execution_substitution_rejected","passed":rejected,"detail":"source hash mutation"});passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round672.training-execution-zero-step-preflight-evidence.v1","round":672,"gate":6,"status":"pass" if passed==len(checks) else "fail","policy_path":"specs/round672_gate6_training_execution_zero_step_preflight.json","policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"certificate_path":"data/round-672-training-execution-zero-step-preflight.json","certificate_sha256":hashlib.sha256(CERT.read_bytes()).hexdigest(),"certificate_receipt_id":receipt,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();OUT.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
