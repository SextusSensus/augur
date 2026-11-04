#!/usr/bin/env python3
"""Gate-4 independent target-hidden held-out dynamics audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_external_heldout_dynamics import HELDOUT_ARGS,ROLE_PACKAGE_ARGS
from src.body_conditioned_external_heldout_dynamics import FAMILIES,build_heldout_dynamics_package,inspect_heldout_dynamics_package,qualify_heldout_dynamics,recompute_one_step,validate_source
from src.body_conditioned_external_role_isolation import inspect_role_isolation_package
from src.body_conditioned_heldout_evaluation import inspect_metric_report
from src.contracts import ContractValidationError
SOURCE,ROLE_ARGS,REQUEST,SUBMISSION,BATCH,REPORT=HELDOUT_ARGS;PACKAGE=ROOT/"packages/round-636-external-heldout-dynamics"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();source=json.loads(SOURCE.read_text());role=inspect_role_isolation_package(*ROLE_PACKAGE_ARGS)["role_isolation"];recomputed=recompute_one_step(REQUEST,SUBMISSION,BATCH);published=inspect_metric_report(REPORT);current=inspect_heldout_dynamics_package(PACKAGE,*HELDOUT_ARGS);value=current["heldout_dynamics"]
 controls={}
 def source_attack(fn:Callable[[dict[str,Any]],None])->bool:
  candidate=copy.deepcopy(source);fn(candidate);return refused(lambda:validate_source(candidate))
 controls["threshold_mutation_refused"]=source_attack(lambda x:x["acceptance_thresholds"].__setitem__("position_rmse_m_max",999.0));controls["metric_omission_refused"]=source_attack(lambda x:x["metric_families"]["state"].pop());controls["test_weight_update_refused"]=source_attack(lambda x:x["policy"].__setitem__("test_may_update_weights",True));controls["target_return_refused"]=source_attack(lambda x:x["policy"].__setitem__("raw_targets_returned",True));controls["aggregate_claim_acceptance_refused"]=source_attack(lambda x:x["policy"].__setitem__("aggregate_only_claims_accepted",True));controls["missing_counterfactual_relabel_refused"]=source_attack(lambda x:x["prediction_artifacts"].__setitem__("counterfactual","present_external"))
 forged=copy.deepcopy(published);forged["metrics"]["position_rmse_m"]=0.0;controls["published_metric_forgery_refused"]=refused(lambda:qualify_heldout_dynamics(source,role,recomputed,forged))
 controls["cross_role_request_refused"]=refused(lambda:recompute_one_step(ROOT/"packages/round-632-heldout-evaluation/validation/request",ROOT/"packages/round-632-heldout-evaluation/validation/submission",BATCH))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round636-heldout-") as directory:
  temp=Path(directory);build_heldout_dynamics_package(*HELDOUT_ARGS,temp/"a");build_heldout_dynamics_package(*HELDOUT_ARGS,temp/"b");controls["byte_deterministic_package"]=all((temp/"a"/f.name).read_bytes()==(temp/"b"/f.name).read_bytes()==(PACKAGE/f.name).read_bytes() for f in (temp/"a").iterdir())
  for key,file in (("qualification_tamper_refused","heldout_dynamics.json"),("status_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_heldout_dynamics_package(damaged,*HELDOUT_ARGS))
 checks={"role_isolation_lineage_bound":value["parent_role_isolation_qualification_id"]==role["role_isolation_qualification_id"],"request_submission_batch_bound":value["request_id"]==recomputed["request_id"] and value["submission_id"]==recomputed["submission_id"] and value["batch_id"]==recomputed["batch_id"],"published_report_independently_recomputed":value["source_report_id"]==published["report_id"] and recomputed==published,"five_metric_families_preregistered":value["preregistered_metric_families"]==list(FAMILIES),"state_metrics_recomputed":set(value["recomputed_metric_families"]["state"])==set(FAMILIES["state"]),"event_metrics_recomputed":set(value["recomputed_metric_families"]["event"])==set(FAMILIES["event"]),"constraint_metrics_recomputed":set(value["recomputed_metric_families"]["constraint"])==set(FAMILIES["constraint"]),"counterfactual_long_horizon_missing":value["missing_metric_families"]==["counterfactual","long_horizon"],"fixture_classification_honest":value["evaluation_classification"]=="initialized_analytic_fixture","target_hidden_metric_only":value["target_hidden"] and not value["raw_targets_returned"] and not value["raw_predictions_returned"],"available_thresholds_recomputed":set(value["threshold_results"])==set(FAMILIES["state"]+FAMILIES["event"]+FAMILIES["constraint"]),"failed_constraint_threshold_preserved":not value["all_available_thresholds_pass"] and not value["threshold_results"]["constraint_violation_binary_accuracy"],"external_evidence_not_fabricated":not value["external_heldout_evidence_complete"] and value["qualification_status"]=="additional_counterfactual_and_long_horizon_evidence_required","source_policy_attacks_refused":all(controls[k] for k in ("threshold_mutation_refused","metric_omission_refused","test_weight_update_refused","target_return_refused","aggregate_claim_acceptance_refused","missing_counterfactual_relabel_refused")),"metric_and_role_attacks_refused":controls["published_metric_forgery_refused"] and controls["cross_role_request_refused"],"package_attacks_refused":controls["qualification_tamper_refused"] and controls["status_tamper_refused"],"byte_deterministic_package":controls["byte_deterministic_package"],"no_training_hardware_deployment_authority":not value["qualified_for_deployment"] and not value["hardware_dispatch_performed"] and not value["physical_execution_authorized"],"next_gate_explicit":value["next_required_gate"]=="calibration_support_evidence"};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round636.external-heldout-dynamics-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"heldout_dynamics_qualification_id":value["heldout_dynamics_qualification_id"],"qualification_status":value["qualification_status"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"external_heldout_evidence_complete":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"qualified_for_deployment":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
