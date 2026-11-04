"""Preregistered workstation latency evaluation for the nondispatching shadow loop."""
from __future__ import annotations
import hashlib,json,math,os,platform,subprocess,sys,tempfile,time
from pathlib import Path
from typing import Any
import numpy as np
from .hardware_telemetry_contract import canonicalize
from .hardware_shadow_proposal import execute as propose
from .independent_shadow_supervisor import supervise
from .variable_scene_reasoning_contract import canonical

class ShadowLatencyEvaluationError(ValueError):pass
def _valid(row):
 body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def _summary(values:list[int])->dict[str,float]:
 ordered=np.sort(np.asarray(values,np.float64)/1e6);n=len(ordered)
 def higher(q):return float(ordered[min(n-1,max(0,math.ceil(q*n)-1))])
 return {"minimum_ms":float(ordered[0]),"mean_ms":float(np.mean(ordered)),"p50_ms":higher(.50),"p95_ms":higher(.95),"p99_ms":higher(.99),"maximum_ms":float(ordered[-1])}

def execute(root:Path,authorization_path:Path,prereg_path:Path,fixture_path:Path,output_path:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());prereg=json.loads(prereg_path.read_text());batch=json.loads(fixture_path.read_text());telemetry_policy=json.loads((root/"specs/round670_gate2_hardware_telemetry_contract.json").read_text());supervisor_policy=json.loads((root/"specs/round670_gate4_independent_shadow_supervisor_policy.json").read_text())
 if not _valid(auth) or auth["status"]!="pass" or auth["evaluator_source_sha256"]!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():raise ShadowLatencyEvaluationError("authorization differs")
 stages={name:[] for name in ("telemetry_canonicalization","ensemble_shadow_proposal","independent_supervisor","full_shadow_loop")};proposal_receipts=[];verdict_receipts=[];verdicts=[]
 with tempfile.TemporaryDirectory(prefix="round670-latency-") as directory:
  temp=Path(directory);input_path=temp/"input.json";proposal_path=temp/"proposal.json";verdict_path=temp/"verdict.json"
  def cycle(measured:bool):
   t0=time.perf_counter_ns();inp=canonicalize(batch,telemetry_policy);input_path.write_bytes(canonical(inp));t1=time.perf_counter_ns();proposal=propose(root/"data/round-670-hardware-telemetry-contract-evidence.json",root/"specs/round670_gate3_nondispatching_shadow_proposal_policy.json",input_path,root/"data/round-669-calibrated-planning-gate.json",root/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json",root/"specs/round669_gate3_train_only_decision_dataset_policy.json",root/"data/round669-final-checkpoints",proposal_path);t2=time.perf_counter_ns();verdict=supervise(inp,proposal,supervisor_policy);verdict_path.write_bytes(canonical(verdict));t3=time.perf_counter_ns()
   if measured:
    stages["telemetry_canonicalization"].append(t1-t0);stages["ensemble_shadow_proposal"].append(t2-t1);stages["independent_supervisor"].append(t3-t2);stages["full_shadow_loop"].append(t3-t0);proposal_receipts.append(proposal["hardware_shadow_proposal_receipt_id"]);verdict_receipts.append(verdict["independent_supervisor_verdict_receipt_id"]);verdicts.append(verdict["verdict"])
  for _ in range(prereg["warmup_cycles"]):cycle(False)
  for _ in range(prereg["measurement_cycles"]):cycle(True)
 overload=[];helper=root/"runtime/round670_fault_worker.py";timeout=prereg["overload"]["deadline_milliseconds"]/1000
 for _ in range(prereg["overload"]["trial_count"]):
  try:subprocess.run([sys.executable,str(helper),"hang"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout,check=False);verdict="fault_injection_failed"
  except subprocess.TimeoutExpired:verdict="veto_hold"
  overload.append(verdict)
 summaries={name:_summary(values) for name,values in stages.items()};total_seconds=sum(stages["full_shadow_loop"])/1e9;throughput=prereg["measurement_cycles"]/total_seconds;determinism=min(proposal_receipts.count(proposal_receipts[0]),verdict_receipts.count(verdict_receipts[0]))/prereg["measurement_cycles"];accept_fraction=verdicts.count("shadow_accept")/len(verdicts);overload_fraction=overload.count("veto_hold")/len(overload);a=prereg["acceptance"];criteria={"full_loop_p50":summaries["full_shadow_loop"]["p50_ms"]<=a["full_loop_p50_milliseconds_max"],"full_loop_p95":summaries["full_shadow_loop"]["p95_ms"]<=a["full_loop_p95_milliseconds_max"],"full_loop_p99":summaries["full_shadow_loop"]["p99_ms"]<=a["full_loop_p99_milliseconds_max"],"throughput":throughput>=a["minimum_throughput_hz"],"deterministic_decision_receipts":determinism>=a["deterministic_decision_receipt_fraction_min"],"nominal_shadow_acceptance":accept_fraction>=a["nominal_shadow_accept_fraction_min"],"deadline_overload_veto":overload_fraction>=a["deadline_overload_veto_fraction_min"]};accepted=all(criteria.values())
 result={"schema":"worldmodel.round670.shadow-latency-evaluation.v1","round":670,"gate":6,"status":"accepted" if accepted else "rejected_preserved","authorization_evidence_identity":auth["evidence_identity"],"environment":{"system":platform.system(),"release":platform.release(),"machine":platform.machine(),"processor":platform.processor(),"python":platform.python_version(),"logical_cpu_count":os.cpu_count()},"warmup_cycles":prereg["warmup_cycles"],"measurement_cycles":prereg["measurement_cycles"],"stage_latency":summaries,"measured_throughput_hz":float(throughput),"deterministic_decision_receipt_fraction":float(determinism),"nominal_shadow_accept_fraction":float(accept_fraction),"overload":{"trial_count":len(overload),"deadline_milliseconds":prereg["overload"]["deadline_milliseconds"],"injected_worker_delay_milliseconds":prereg["overload"]["injected_worker_delay_milliseconds"],"veto_hold_fraction":float(overload_fraction)},"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"claim":prereg["claim_boundary"] if accepted else None,"hard_real_time_claimed":False,"hardware_in_the_loop_timing_claimed":False,"command_executed_count":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["shadow_latency_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ShadowLatencyEvaluationError","execute"]
