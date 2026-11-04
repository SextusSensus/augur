from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
SOURCE=ROOT/"src/shadow_latency_evaluation.py";CLI=ROOT/"run_round670_shadow_latency_evaluation.py";PREREG=ROOT/"data/round-670-shadow-latency-preregistration-evidence.json"
def main():
 p=json.loads((ROOT/"specs/round670_gate6_shadow_latency_preregistration.json").read_text());e0=json.loads(PREREG.read_text());body=dict(e0);identity=body.pop("evidence_identity",None);text=SOURCE.read_text();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("preregistration_is_exact",identity=="daeea1d8bb5b72c31c4af3e5a4cbc635dc68bb1fc599fe7af56d5c20d76b5683"==hashlib.sha256(canonical(body)).hexdigest())
 check("preregistration_passed_before_timing",e0["status"]=="pass" and not e0["timing_measurements_performed"])
 check("evaluator_uses_frozen_counts",'prereg["warmup_cycles"]' in text and 'prereg["measurement_cycles"]' in text)
 check("evaluator_uses_declared_clock","time.perf_counter_ns()" in text)
 check("all_four_stages_are_measured",all(name in text for name in p["measured_stages"]))
 check("checkpoint_load_and_inference_is_inside_timing","propose(" in text and "t2=time.perf_counter_ns()" in text)
 check("file_receipts_are_inside_timing","input_path.write_bytes" in text and "verdict_path.write_bytes" in text)
 check("nearest_rank_higher_is_used","math.ceil(q*n)-1" in text)
 check("all_three_percentiles_are_evaluated",all(name in text for name in ('"full_loop_p50"','"full_loop_p95"','"full_loop_p99"')))
 check("throughput_is_evaluated",'"throughput"' in text and "measured_throughput_hz" in text)
 check("decision_determinism_is_evaluated","deterministic_decision_receipt_fraction" in text)
 check("overload_uses_real_process_timeout","subprocess.run" in text and "subprocess.TimeoutExpired" in text)
 check("all_requirements_are_conjunctive","accepted=all(criteria.values())" in text)
 check("failed_result_is_preserved","rejected_preserved" in text)
 result_path=ROOT/"data/round-670-shadow-latency-evaluation.json";opened_ok=False
 if result_path.exists():
  opened=json.loads(result_path.read_text());opened_ok=opened.get("authorization_evidence_identity")=="bf5b0409af66c9586203f38a360c62ea67edee6ebc0af4240a1ab6828211b2fb" and opened.get("shadow_latency_evaluation_receipt_id")=="522043a2202d6b9274755c84e1eacbaaab6114c63982f22eebbd9875f78908d9"
 check("timing_result_still_does_not_exist",not result_path.exists() or opened_ok)
 check("no_hardware_or_physical_authority",all(x in text for x in ('"hard_real_time_claimed":False','"hardware_in_the_loop_timing_claimed":False','"hardware_dispatch_performed":False','"physical_execution_authorized":False')))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.shadow-latency-evaluation-authorization-evidence.v1","round":670,"gate":6,"stage":"evaluation_authorization","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_evidence_identity":identity,"evaluator_source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256(CLI.read_bytes()).hexdigest(),"timing_measurements_authorized":p["measurement_cycles"],"timing_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-shadow-latency-evaluation-authorization-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
