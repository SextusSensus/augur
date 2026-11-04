from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.shadow_latency_evaluation import execute
from src.variable_scene_reasoning_contract import canonical
SEALED=ROOT/"data/round-670-shadow-latency-evaluation.json";EXPECTED="522043a2202d6b9274755c84e1eacbaaab6114c63982f22eebbd9875f78908d9"
def main():
 sealed=json.loads(SEALED.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="round670-latency-replay-") as directory:
  replay=execute(ROOT,ROOT/"data/round-670-shadow-latency-evaluation-authorization-evidence.json",ROOT/"specs/round670_gate6_shadow_latency_preregistration.json",ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json",Path(directory)/"latency.json")
  check("independent_measurement_is_accepted",replay["status"]=="accepted" and replay["criteria_passed"]==replay["criteria_total"]==7)
  check("independent_population_is_exact",replay["warmup_cycles"]==32 and replay["measurement_cycles"]==256 and replay["overload"]["trial_count"]==8)
  check("independent_percentiles_pass",all(replay["acceptance_criteria"][name] for name in ("full_loop_p50","full_loop_p95","full_loop_p99")))
  check("independent_throughput_passes",replay["acceptance_criteria"]["throughput"])
  check("independent_receipts_are_deterministic",replay["deterministic_decision_receipt_fraction"]==1.0)
  check("independent_overloads_fail_closed",replay["overload"]["veto_hold_fraction"]==1.0)
 check("sealed_receipt_is_exact",sealed["shadow_latency_evaluation_receipt_id"]==EXPECTED)
 check("sealed_result_is_accepted",sealed["status"]=="accepted" and sealed["criteria_passed"]==sealed["criteria_total"]==7)
 check("sealed_population_is_exact",sealed["warmup_cycles"]==32 and sealed["measurement_cycles"]==256)
 check("sealed_full_loop_percentiles_pass",sealed["stage_latency"]["full_shadow_loop"]["p50_ms"]<=25 and sealed["stage_latency"]["full_shadow_loop"]["p95_ms"]<=50 and sealed["stage_latency"]["full_shadow_loop"]["p99_ms"]<=100)
 check("sealed_throughput_passes",sealed["measured_throughput_hz"]>=20)
 check("ensemble_is_measured_inside_loop",sealed["stage_latency"]["ensemble_shadow_proposal"]["mean_ms"]>sealed["stage_latency"]["telemetry_canonicalization"]["mean_ms"])
 check("sealed_decisions_are_deterministic",sealed["deterministic_decision_receipt_fraction"]==1.0 and sealed["nominal_shadow_accept_fraction"]==1.0)
 check("sealed_overload_is_exact",sealed["overload"]["trial_count"]==8 and sealed["overload"]["veto_hold_fraction"]==1.0)
 check("claim_is_workstation_and_nondispatching","repository-fixture" in sealed["claim"] and "recorded workstation" in sealed["claim"])
 check("no_real_time_hil_dispatch_or_physical_claim",not sealed["hard_real_time_claimed"] and not sealed["hardware_in_the_loop_timing_claimed"] and sealed["command_executed_count"]==0 and not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.shadow-latency-evaluation-evidence.v1","round":670,"gate":6,"stage":"independent_measurement_replay","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"shadow_latency_evaluation_receipt_id":sealed["shadow_latency_evaluation_receipt_id"],"sealed_criteria_passed":sealed["criteria_passed"],"sealed_criteria_total":sealed["criteria_total"],"independent_replay_criteria_passed":replay["criteria_passed"],"independent_replay_criteria_total":replay["criteria_total"],"measurement_cycles_replayed":256,"overload_trials_replayed":8,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-shadow-latency-evaluation-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
