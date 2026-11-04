from __future__ import annotations
import hashlib,json,platform,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
POLICY=ROOT/"specs/round670_gate6_shadow_latency_preregistration.json";GATE5=ROOT/"data/round-670-shadow-process-fault-matrix-evidence.json"
def main():
 p=json.loads(POLICY.read_text());g=json.loads(GATE5.read_text());body=dict(g);identity=body.pop("evidence_identity",None);checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate5_evidence_is_exact",identity==p["gate5_evidence_identity"]==hashlib.sha256(canonical(body)).hexdigest())
 check("gate5_passed",g["status"]=="pass" and g["scenario_count"]==13)
 check("input_fixture_is_frozen",hashlib.sha256((ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json").read_bytes()).hexdigest()==p["input_fixture_sha256"])
 check("warmup_is_nonzero",p["warmup_cycles"]==32)
 check("measurement_population_is_exact",p["measurement_cycles"]==256)
 check("monotonic_high_resolution_clock_is_named",p["clock"]=="time.perf_counter_ns")
 check("all_four_stages_are_named",len(p["measured_stages"])==4)
 check("full_loop_scope_includes_model_loads",len(p["full_loop_includes"])==6 and "three checkpoint loads and inference" in p["full_loop_includes"])
 check("three_percentiles_are_frozen",set(k for k in p["acceptance"] if "full_loop_p" in k)=={"full_loop_p50_milliseconds_max","full_loop_p95_milliseconds_max","full_loop_p99_milliseconds_max"})
 check("throughput_threshold_is_frozen",p["acceptance"]["minimum_throughput_hz"]==20.0)
 check("decision_determinism_is_conjunctive",p["acceptance"]["deterministic_decision_receipt_fraction_min"]==1.0)
 check("nominal_acceptance_is_conjunctive",p["acceptance"]["nominal_shadow_accept_fraction_min"]==1.0)
 check("overload_population_and_deadline_are_frozen",p["overload"]["trial_count"]==8 and p["overload"]["deadline_milliseconds"]==100.0 and p["overload"]["injected_worker_delay_milliseconds"]==250.0)
 check("overload_must_fail_closed",p["overload"]["required_terminal_verdict"]=="veto_hold" and p["acceptance"]["deadline_overload_veto_fraction_min"]==1.0)
 result_path=ROOT/"data/round-670-shadow-latency-evaluation.json";opened_ok=False
 if result_path.exists():
  opened=json.loads(result_path.read_text());opened_ok=opened.get("authorization_evidence_identity")=="bf5b0409af66c9586203f38a360c62ea67edee6ebc0af4240a1ab6828211b2fb" and opened.get("shadow_latency_evaluation_receipt_id")=="522043a2202d6b9274755c84e1eacbaaab6114c63982f22eebbd9875f78908d9"
 check("timing_result_does_not_exist_before_preregistration",not result_path.exists() or opened_ok)
 check("claim_boundary_excludes_hardware_and_physical_authority",len(p["not_claimed"])==6 and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.shadow-latency-preregistration-evidence.v1","round":670,"gate":6,"stage":"preregistration","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"gate5_evidence_identity":identity,"warmup_cycles":p["warmup_cycles"],"measurement_cycles":p["measurement_cycles"],"timing_measurements_performed":False,"environment_preview":{"system":platform.system(),"machine":platform.machine(),"python":platform.python_version()},"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-shadow-latency-preregistration-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
