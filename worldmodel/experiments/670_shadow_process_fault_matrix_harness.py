from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.shadow_process_fault_matrix import execute
from src.variable_scene_reasoning_contract import canonical
POLICY=ROOT/"specs/round670_gate5_shadow_process_fault_matrix_policy.json";SEALED=ROOT/"data/round-670-shadow-process-fault-matrix.json"
def main():
 policy=json.loads(POLICY.read_text());sealed=json.loads(SEALED.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="round670-fault-replay-") as directory:
  replay=execute(ROOT,ROOT/"data/round-670-independent-shadow-supervisor-evidence.json",Path(directory)/"faults.json");check("full_process_matrix_replays_exactly",canonical(replay)==canonical(sealed))
 check("development_receipt_is_bound",sealed["shadow_process_fault_matrix_receipt_id"]==policy["development_run_receipt_id"])
 check("gate4_lineage_is_exact",sealed["gate4_evidence_identity"]==policy["gate4_evidence_identity"])
 check("all_thirteen_scenarios_are_exact",sealed["scenario_count"]==13 and [r["scenario"] for r in sealed["scenarios"]]==policy["scenarios"])
 check("nominal_is_the_only_shadow_accept",sealed["nominal_shadow_accept_count"]==policy["expected_counts"]["shadow_accept"]==1 and sealed["scenarios"][0]["terminal_verdict"]=="shadow_accept")
 check("emergency_stop_is_the_only_confirmed_hold",sealed["hold_confirmed_count"]==policy["expected_counts"]["hold_confirmed"]==1 and sealed["scenarios"][4]["terminal_verdict"]=="hold_confirmed")
 check("all_faults_end_in_veto",sealed["veto_hold_count"]==policy["expected_counts"]["veto_hold"]==11)
 check("telemetry_faults_fail_closed",all(sealed["scenarios"][i]["terminal_verdict"]=="veto_hold" for i in (1,2,3)))
 check("checkpoint_corruption_fails_closed",sealed["scenarios"][5]["cause"]=="proposal_process_failure" and sealed["scenarios"][5]["terminal_verdict"]=="veto_hold")
 check("proposal_timeout_and_crash_fail_closed",all(sealed["scenarios"][i]["terminal_verdict"]=="veto_hold" for i in (6,7)))
 check("supervisor_timeout_and_crash_fail_closed",all(sealed["scenarios"][i]["terminal_verdict"]=="veto_hold" for i in (8,9)))
 check("unsafe_action_identity_and_authority_fail_closed",all(sealed["scenarios"][i]["terminal_verdict"]=="veto_hold" for i in (10,11,12)))
 check("every_terminal_receipt_is_content_addressed",all(len(r["terminal_receipt_id"])==64 for r in sealed["scenarios"]))
 check("no_command_was_executed",sealed["command_executed_count"]==0 and all(not r["command_executed"] for r in sealed["scenarios"]))
 check("latency_was_not_accepted",policy["runtime_measurements_are_not_latency_acceptance"])
 check("no_dispatch_deployment_or_physical_authority",not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.shadow-process-fault-matrix-evidence.v1","round":670,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate4_evidence_identity":policy["gate4_evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"implementation_sha256":hashlib.sha256((ROOT/"src/shadow_process_fault_matrix.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"run_round670_shadow_process_fault_matrix.py").read_bytes()).hexdigest(),"fault_worker_sha256":hashlib.sha256((ROOT/"runtime/round670_fault_worker.py").read_bytes()).hexdigest(),"shadow_process_fault_matrix_receipt_id":sealed["shadow_process_fault_matrix_receipt_id"],"scenario_count":13,"veto_hold_count":11,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-shadow-process-fault-matrix-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
