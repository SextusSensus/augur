#!/usr/bin/env python3
"""Gate-5 calibration/test isolation, mutation, and single-use audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_calibration_test_lifecycle import build_calibration_test_lifecycle,inspect_calibration_test_lifecycle,recompute_lifecycle,validate_lifecycle_policy
from src.contracts import ContractValidationError
POLICY=ROOT/"examples/round637_calibration_test_lifecycle/policy.json";METRICS=ROOT/"packages/round-637-independent-blind-metrics";METRIC_POLICY=ROOT/"examples/round637_independent_metrics/policy.json";CHALLENGE=ROOT/"packages/round-637-evaluator-blind-challenge";PREDICTION=ROOT/"packages/round-637-blind-prediction-commitment";OPENING=ROOT/"packages/round-637-controlled-target-opening";PREDECESSOR=ROOT/"packages/round-636-external-evidence-submission";PACKAGE=ROOT/"packages/round-637-calibration-test-lifecycle"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def validate(value:dict[str,Any])->dict[str,Any]:return validate_lifecycle_policy(value,METRICS,METRIC_POLICY,CHALLENGE,PREDICTION,OPENING,PREDECESSOR)
def inspect(package:Path,policy:Path=POLICY,metrics:Path=METRICS)->dict[str,Any]:return inspect_calibration_test_lifecycle(package,policy,metrics,METRIC_POLICY,CHALLENGE,PREDICTION,OPENING,PREDECESSOR)
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect(PACKAGE);lifecycle=current["lifecycle"];policy=json.loads(POLICY.read_text());controls={};attacks={}
 overlap=copy.deepcopy(policy);overlap["roles"]["test"][0]=overlap["roles"]["calibration"][0];attacks["role_overlap_refused"]=overlap
 omission=copy.deepcopy(policy);omission["roles"]["test"].pop();attacks["case_omission_refused"]=omission
 reorder=copy.deepcopy(policy);reorder["roles"]["calibration"].reverse();attacks["noncanonical_roles_refused"]=reorder
 outputs=copy.deepcopy(policy);outputs["allowed_calibration_outputs"].append("model_weights");attacks["undeclared_calibration_output_refused"]=outputs
 quantile=copy.deepcopy(policy);quantile["state_error_quantile_level"]=1.0;attacks["quantile_domain_refused"]=quantile
 repeated=copy.deepcopy(policy);repeated["test_open_limit"]=2;attacks["repeated_test_open_refused"]=repeated
 model=copy.deepcopy(policy);model["mutations"]["model_weights"]=True;attacks["model_update_refused"]=model
 selection=copy.deepcopy(policy);selection["mutations"]["checkpoint_selection"]=True;attacks["checkpoint_selection_refused"]=selection
 threshold=copy.deepcopy(policy);threshold["mutations"]["metric_thresholds"]=True;attacks["threshold_update_refused"]=threshold
 test_cal=copy.deepcopy(policy);test_cal["mutations"]["calibration_objects_from_test"]=True;attacks["test_calibration_leak_refused"]=test_cal
 lineage=copy.deepcopy(policy);lineage["metric_report_id"]="0"*64;attacks["metric_lineage_refused"]=lineage
 authority=copy.deepcopy(policy);authority["authority"]["training_permitted"]=True;attacks["training_authority_refused"]=authority
 for name,value in attacks.items():controls[name]=refused(lambda value=value:validate(value))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round637-lifecycle-") as directory:
  temp=Path(directory);build_calibration_test_lifecycle(POLICY,METRICS,METRIC_POLICY,CHALLENGE,PREDICTION,OPENING,PREDECESSOR,temp/"a");build_calibration_test_lifecycle(POLICY,METRICS,METRIC_POLICY,CHALLENGE,PREDICTION,OPENING,PREDECESSOR,temp/"b");files=sorted(path.relative_to(temp/"a") for path in (temp/"a").rglob("*") if path.is_file());deterministic=all((temp/"a"/name).read_bytes()==(temp/"b"/name).read_bytes()==(PACKAGE/name).read_bytes() for name in files)
  changed=copy.deepcopy(policy);changed["roles"]={"calibration":policy["roles"]["test"],"test":policy["roles"]["calibration"]};changed_path=temp/"changed.json";changed_path.write_text(json.dumps(changed));controls["postopen_role_change_refused"]=refused(lambda:inspect(PACKAGE,changed_path))
  damaged_metrics=temp/"metrics";shutil.copytree(METRICS,damaged_metrics);(damaged_metrics/"metric_report.json").write_bytes(b"bad");controls["metric_report_tamper_refused"]=refused(lambda:inspect(PACKAGE,metrics=damaged_metrics))
  for key,file in (("lifecycle_tamper_refused","lifecycle.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
 cal=lifecycle["calibration_object"];test=lifecycle["test_result"];checks={"evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519","complete_four_receipt_lineage":all(len(lifecycle[name])==64 for name in ("challenge_receipt","prediction_commitment_id","target_opening_receipt","metric_report_id")),"roles_complete_disjoint":lifecycle["role_overlap_count"]==0 and sorted(lifecycle["roles"]["calibration"]+lifecycle["roles"]["test"])==["arm-contact-001","arm-free-motion-001","mobile-free-motion-001","mobile-obstacle-001"],"calibration_reads_calibration_only":cal["source_case_ids"]==lifecycle["roles"]["calibration"] and cal["test_case_reads"]==0,"calibration_outputs_preregistered":set(cal)=={"schema","source_role","source_case_ids","state_error_quantile_level","state_error_quantile","event_brier_mean","test_case_reads","model_updates","checkpoint_selections","metric_threshold_updates","training_recipe_updates","calibration_object_id"},"test_single_use":test["test_open_count"]==lifecycle["test_open_count"]==lifecycle["test_open_limit"]==1,"test_never_tunes":not any(test[name] for name in ("used_for_model_update","used_for_checkpoint_selection","used_for_threshold_selection","used_for_recipe_change","used_for_calibration_object")),"event_chain_complete":[item["state"] for item in lifecycle["events"]]==["roles_frozen","calibration_opened","calibration_finalized","test_opened","test_evaluated"],"role_and_statistical_attacks_refused":all(controls[name] for name in ("role_overlap_refused","case_omission_refused","noncanonical_roles_refused","undeclared_calibration_output_refused","quantile_domain_refused")),"single_use_and_mutation_attacks_refused":all(controls[name] for name in ("repeated_test_open_refused","model_update_refused","checkpoint_selection_refused","threshold_update_refused","test_calibration_leak_refused")),"lineage_and_authority_attacks_refused":controls["metric_lineage_refused"] and controls["training_authority_refused"],"postopen_role_change_refused":controls["postopen_role_change_refused"],"upstream_and_package_tampering_refused":controls["metric_report_tamper_refused"] and controls["lifecycle_tamper_refused"] and controls["signature_tamper_refused"] and controls["manifest_tamper_refused"],"byte_deterministic_package":deterministic,"development_fixture_not_external_evidence":lifecycle["fixture_evidence_only"] and current["signature"]["key_class"]=="development-fixture" and not current["signature"]["production_trusted"],"no_external_evaluation_training_hardware_deployment_authority":not lifecycle["actual_external_evaluation_performed"] and not lifecycle["actual_training_executed"] and not lifecycle["hardware_dispatch_performed"] and not lifecycle["deployment_approved"] and not lifecycle["physical_execution_authorized"]};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round637.calibration-test-lifecycle-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"lifecycle_id":lifecycle["lifecycle_id"],"calibration_object_id":cal["calibration_object_id"],"test_result_id":test["test_result_id"],"calibration_case_count":len(cal["source_case_ids"]),"test_case_count":len(test["source_case_ids"]),"test_open_count":lifecycle["test_open_count"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
