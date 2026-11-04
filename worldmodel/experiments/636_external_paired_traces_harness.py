#!/usr/bin/env python3
"""Gate-6 paired simulator/hardware alignment and residual audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_external_paired_traces import CALIBRATION_PACKAGE_ARGS,PAIRED_TRACE_ARGS
from src.body_conditioned_external_calibration_support import inspect_calibration_support_package
from src.body_conditioned_external_paired_traces import ALIGNMENT,THRESHOLDS,build_paired_trace_package,inspect_paired_trace_package,qualify_paired_traces,validate_and_recompute
from src.contracts import ContractValidationError
SOURCE,CALIBRATION_ARGS=PAIRED_TRACE_ARGS;PACKAGE=ROOT/"packages/round-636-external-paired-traces"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def fixture()->dict[str,Any]:
 source=json.loads(SOURCE.read_text());samples=[];action=hashlib.sha256(b"action").hexdigest()
 for i in range(10):
  sim=[i*.01,0.,0.];hw=[i*.01+.001,0.,0.];samples.append({"sample_index":i,"episode_id":"episode-external-1","simulator_timestamp_ns":1_000_000_000+i*10_000_000,"hardware_timestamp_ns":1_001_000_000+i*10_000_000,"action_receipt":action,"frame":"canonical-world","units":{"position":"m","linear_velocity":"m/s","time":"ns"},"simulator_state":{"position_m":sim,"linear_velocity_m_per_s":[.1,0,0],"contact_mode":"touching"},"hardware_state":{"position_m":hw,"linear_velocity_m_per_s":[.101,0,0],"contact_mode":"touching"}})
 source["pairs"]=[{"pair_id":"pair-external-1","embodiment_id":"arm","task_id":"push","episode_id":"episode-external-1","simulator_source_receipt":hashlib.sha256(b"sim").hexdigest(),"hardware_source_receipt":hashlib.sha256(b"hardware").hexdigest(),"samples":samples}];return source
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();source=json.loads(SOURCE.read_text());calibration=inspect_calibration_support_package(*CALIBRATION_PACKAGE_ARGS)["calibration_support"];current=inspect_paired_trace_package(PACKAGE,*PAIRED_TRACE_ARGS);value=current["paired_traces"];trained=copy.deepcopy(calibration);trained["external_calibration_evidence_complete"]=True;trained["all_strata_pass"]=True;good=fixture();future=qualify_paired_traces(good,trained);controls={"incomplete_upstream_pair_refused":refused(lambda:qualify_paired_traces(good,calibration))}
 def attack(fn:Callable[[dict[str,Any]],None])->bool:
  candidate=fixture();fn(candidate);return refused(lambda:validate_and_recompute(candidate,True))
 controls["same_source_receipt_refused"]=attack(lambda x:x["pairs"][0].__setitem__("hardware_source_receipt",x["pairs"][0]["simulator_source_receipt"]));controls["time_skew_refused"]=attack(lambda x:x["pairs"][0]["samples"][0].__setitem__("hardware_timestamp_ns",2_000_000_000));controls["frame_mismatch_refused"]=attack(lambda x:x["pairs"][0]["samples"][0].__setitem__("frame","robot-base"));controls["unit_mismatch_refused"]=attack(lambda x:x["pairs"][0]["samples"][0]["units"].__setitem__("position","cm"));controls["sample_order_refused"]=attack(lambda x:x["pairs"][0]["samples"][1].__setitem__("sample_index",7));controls["episode_mismatch_refused"]=attack(lambda x:x["pairs"][0]["samples"][0].__setitem__("episode_id","other"));controls["short_pair_refused"]=attack(lambda x:x["pairs"][0].__setitem__("samples",x["pairs"][0]["samples"][:9]));controls["nonfinite_state_refused"]=attack(lambda x:x["pairs"][0]["samples"][0]["hardware_state"]["position_m"].__setitem__(0,float("nan")))
 bad=fixture();bad["pairs"][0]["samples"][0]["hardware_state"]["position_m"]=[1.,0.,0.];future_bad=qualify_paired_traces(bad,trained)
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round636-paired-") as directory:
  temp=Path(directory);build_paired_trace_package(*PAIRED_TRACE_ARGS,temp/"a");build_paired_trace_package(*PAIRED_TRACE_ARGS,temp/"b");controls["byte_deterministic_package"]=all((temp/"a"/f.name).read_bytes()==(temp/"b"/f.name).read_bytes()==(PACKAGE/f.name).read_bytes() for f in (temp/"a").iterdir())
  for key,file in (("qualification_tamper_refused","paired_traces.json"),("status_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_paired_trace_package(damaged,*PAIRED_TRACE_ARGS))
 checks={"calibration_lineage_bound":value["parent_calibration_support_qualification_id"]==calibration["calibration_support_qualification_id"],"clock_frame_keys_units_preregistered":value["alignment"]==ALIGNMENT,"five_residual_thresholds_preregistered":value["thresholds"]==THRESHOLDS,"no_current_pairs_honest":value["pair_results"]==[] and not value["paired_hardware_evidence_complete"],"simulator_not_hardware_evidence":not value["simulator_success_treated_as_hardware_evidence"],"current_status_requests_real_pairs":value["qualification_status"]=="additional_paired_hardware_trace_evidence_required","future_pair_metrics_recomputed":future["paired_hardware_evidence_complete"] and future["all_pairs_pass"] and future["pair_results"][0]["metrics"]["samples"]==10,"future_pair_lineage_preserved":future["pair_results"][0]["simulator_source_receipt"]!=future["pair_results"][0]["hardware_source_receipt"],"future_failed_residual_blocks_progression":future_bad["paired_hardware_evidence_complete"] and not future_bad["all_pairs_pass"] and future_bad["qualification_status"]=="additional_paired_hardware_trace_evidence_required","upstream_and_source_attacks_refused":controls["incomplete_upstream_pair_refused"] and controls["same_source_receipt_refused"],"alignment_attacks_refused":all(controls[k] for k in ("time_skew_refused","frame_mismatch_refused","unit_mismatch_refused","sample_order_refused","episode_mismatch_refused")),"sample_integrity_attacks_refused":controls["short_pair_refused"] and controls["nonfinite_state_refused"],"package_attacks_refused":controls["qualification_tamper_refused"] and controls["status_tamper_refused"],"byte_deterministic_package":controls["byte_deterministic_package"],"no_dispatch_deployment_authority":not value["hardware_dispatch_performed"] and not value["qualified_for_deployment"] and not value["physical_execution_authorized"],"next_gate_explicit":value["next_required_gate"]=="independent_stop_braking_evidence"};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round636.external-paired-trace-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"paired_trace_qualification_id":value["paired_trace_qualification_id"],"qualification_status":value["qualification_status"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"paired_hardware_evidence_complete":False,"hardware_pairs_accepted":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"qualified_for_deployment":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
