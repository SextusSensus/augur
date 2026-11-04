#!/usr/bin/env python3
"""Gate-5 stratum-aware calibration, support, shift, and risk audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_external_calibration_support import CALIBRATION_ARGS,HELDOUT_PACKAGE_ARGS
from src.body_conditioned_external_calibration_support import METRICS,STRATA,build_calibration_support_package,inspect_calibration_support_package,qualify_calibration_support,validate_source
from src.body_conditioned_external_heldout_dynamics import inspect_heldout_dynamics_package
from src.contracts import ContractValidationError
SOURCE,HELDOUT_ARGS=CALIBRATION_ARGS;PACKAGE=ROOT/"packages/round-636-external-calibration-support"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();source=json.loads(SOURCE.read_text());heldout=inspect_heldout_dynamics_package(*HELDOUT_PACKAGE_ARGS)["heldout_dynamics"];current=inspect_calibration_support_package(PACKAGE,*CALIBRATION_ARGS);value=current["calibration_support"];controls={}
 def attack(fn:Callable[[dict[str,Any]],None])->bool:
  candidate=copy.deepcopy(source);fn(candidate);return refused(lambda:validate_source(candidate,False))
 controls["threshold_mutation_refused"]=attack(lambda x:x["thresholds"].__setitem__("minimum_conformal_coverage",0.0));controls["method_mutation_refused"]=attack(lambda x:x["methods"].__setitem__("conformal","claimed-coverage"));controls["stratum_omission_refused"]=attack(lambda x:x["strata"].pop());controls["duplicate_stratum_refused"]=attack(lambda x:x["strata"].__setitem__(1,copy.deepcopy(x["strata"][0])));controls["missing_measurement_claim_refused"]=attack(lambda x:x["strata"][0]["metrics"].__setitem__("support_count",30));controls["incomplete_lifecycle_present_claim_refused"]=attack(lambda x:x["strata"][0].__setitem__("evidence_status","present_external"));controls["calibration_weight_update_refused"]=attack(lambda x:x["policy"].__setitem__("calibration_may_update_weights",True));controls["aggregate_only_acceptance_refused"]=attack(lambda x:x["policy"].__setitem__("aggregate_only_is_insufficient",False))
 trained=copy.deepcopy(heldout);trained["external_heldout_evidence_complete"]=True;passing=copy.deepcopy(source)
 good={"epistemic_uncertainty":.01,"aleatoric_uncertainty":.02,"conformal_coverage":.95,"expected_calibration_error":.02,"distribution_shift_score":.03,"support_count":100,"support_probability":.98,"constraint_risk_upper_bound":.005}
 for row in passing["strata"]:row["evidence_status"]="present_external";row["metrics"]=dict(good)
 future=qualify_calibration_support(passing,trained);bad=copy.deepcopy(passing);bad["strata"][2]["metrics"]["conformal_coverage"]=.5;future_bad=qualify_calibration_support(bad,trained)
 invalid=copy.deepcopy(passing);invalid["strata"][0]["metrics"]["support_probability"]=1.1;controls["out_of_domain_measurement_refused"]=refused(lambda:validate_source(invalid,True))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round636-calibration-") as directory:
  temp=Path(directory);build_calibration_support_package(*CALIBRATION_ARGS,temp/"a");build_calibration_support_package(*CALIBRATION_ARGS,temp/"b");controls["byte_deterministic_package"]=all((temp/"a"/f.name).read_bytes()==(temp/"b"/f.name).read_bytes()==(PACKAGE/f.name).read_bytes() for f in (temp/"a").iterdir())
  for key,file in (("qualification_tamper_refused","calibration_support.json"),("status_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_calibration_support_package(damaged,*CALIBRATION_ARGS))
 checks={"heldout_lineage_bound":value["parent_heldout_dynamics_qualification_id"]==heldout["heldout_dynamics_qualification_id"],"seven_methods_preregistered":len(value["methods"])==7,"eight_thresholds_preregistered":len(value["thresholds"])==8,"five_required_strata_explicit":value["required_strata"]==[f"{a}:{b}" for a,b in STRATA],"eight_metrics_per_stratum":all(set(x["metrics"])==set(METRICS) for x in value["stratum_results"].values()),"all_current_measurements_missing":all(not x["evidence_available"] and all(v is None for v in x["metrics"].values()) for x in value["stratum_results"].values()),"initialized_fixture_classification_preserved":value["checkpoint_evaluation_classification"]=="initialized_analytic_fixture","external_evidence_not_fabricated":not value["external_calibration_evidence_complete"] and not value["all_strata_pass"] and value["qualification_status"]=="additional_calibration_support_evidence_required","future_complete_evidence_is_evaluable":future["external_calibration_evidence_complete"] and future["all_strata_pass"] and future["qualification_status"]=="ready_for_paired_simulator_hardware_traces","future_failed_stratum_blocks_progression":future_bad["external_calibration_evidence_complete"] and not future_bad["all_strata_pass"] and future_bad["qualification_status"]=="additional_calibration_support_evidence_required","preregistration_attacks_refused":all(controls[k] for k in ("threshold_mutation_refused","method_mutation_refused","stratum_omission_refused","duplicate_stratum_refused")),"missingness_and_lifecycle_attacks_refused":all(controls[k] for k in ("missing_measurement_claim_refused","incomplete_lifecycle_present_claim_refused","out_of_domain_measurement_refused")),"authority_policy_attacks_refused":controls["calibration_weight_update_refused"] and controls["aggregate_only_acceptance_refused"],"package_attacks_refused":controls["qualification_tamper_refused"] and controls["status_tamper_refused"],"byte_deterministic_package":controls["byte_deterministic_package"],"no_hardware_deployment_authority":not value["qualified_for_deployment"] and not value["hardware_dispatch_performed"] and not value["physical_execution_authorized"],"next_gate_explicit":value["next_required_gate"]=="paired_simulator_hardware_traces"};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round636.external-calibration-support-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"calibration_support_qualification_id":value["calibration_support_qualification_id"],"qualification_status":value["qualification_status"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"external_calibration_evidence_complete":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"qualified_for_deployment":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
