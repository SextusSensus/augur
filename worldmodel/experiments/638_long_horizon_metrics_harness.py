#!/usr/bin/env python3
"""Gate-5 horizon-resolved state, event, constraint, drift, and aggregate audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_long_horizon_metrics import build_long_horizon_report,inspect_long_horizon_report,recompute,validate_policy
from src.contracts import ContractValidationError
POLICY=ROOT/"examples/round638_long_horizon_metrics/policy.json";CAUSAL=ROOT/"packages/round-638-causal-episode-manifest";COMMITMENT=ROOT/"packages/round-638-blind-trajectory-commitment";OPENING=ROOT/"packages/round-638-controlled-trajectory-opening";REQUEST=ROOT/"examples/round638_trajectory_opening/request.json";PACKAGE=ROOT/"packages/round-638-long-horizon-metrics"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def inspect(package:Path,policy:Path=POLICY,commitment:Path=COMMITMENT,opening:Path=OPENING)->dict[str,Any]:return inspect_long_horizon_report(package,policy,CAUSAL,commitment,opening,REQUEST)
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect(PACKAGE);report=current["report"];policy=json.loads(POLICY.read_text());controls={};mutations={}
    value=copy.deepcopy(policy);value["trajectory_opening_receipt"]="0"*64;mutations["opening_lineage_refused"]=value
    value=copy.deepcopy(policy);value["horizons"]=[1,8];mutations["horizon_omission_refused"]=value
    value=copy.deepcopy(policy);value["state_weights"].pop();mutations["weight_omission_refused"]=value
    value=copy.deepcopy(policy);value["discount_factor"]=1.1;mutations["discount_domain_refused"]=value
    value=copy.deepcopy(policy);value["drift_denominator_floor"]=0;mutations["drift_floor_refused"]=value
    value=copy.deepcopy(policy);value["thresholds"]["maximum_state_rmse_by_horizon"].pop("8");mutations["per_horizon_threshold_omission_refused"]=value
    value=copy.deepcopy(policy);value["authority"]["threshold_updates_permitted"]=True;mutations["threshold_authority_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_policy(value,CAUSAL,COMMITMENT,OPENING,REQUEST))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-long-horizon-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_long_horizon_report(POLICY,CAUSAL,COMMITMENT,OPENING,REQUEST,first);build_long_horizon_report(POLICY,CAUSAL,COMMITMENT,OPENING,REQUEST,second);names=sorted(f.relative_to(first) for f in first.rglob("*") if f.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        changed=copy.deepcopy(policy);changed["thresholds"]["maximum_drift_amplification"]=6.0;changed_path=temp/"changed.json";changed_path.write_text(json.dumps(changed));controls["posthoc_threshold_change_refused"]=refused(lambda:inspect(PACKAGE,changed_path))
        damaged_prediction=temp/"prediction";shutil.copytree(COMMITMENT,damaged_prediction);(damaged_prediction/"trajectory_commitment.json").write_bytes(b"bad");controls["prediction_tamper_refused"]=refused(lambda:inspect(PACKAGE,commitment=damaged_prediction))
        damaged_opening=temp/"opening";shutil.copytree(OPENING,damaged_opening);(damaged_opening/"targets/mobile-obstacle-test-a/h8.json").write_bytes(b"bad");controls["target_tamper_refused"]=refused(lambda:inspect(PACKAGE,opening=damaged_opening))
        for key,file in (("report_tamper_refused","long_horizon_report.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect(relocated)["report"]==report
    expected=recompute(policy,CAUSAL,COMMITMENT,OPENING,REQUEST);per=report["metrics"]["per_horizon"];all_per_horizon=all(v for group in report["per_horizon_threshold_results"].values() for v in group.values())
    checks={"development_evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519" and current["signature"]["key_class"]=="development-fixture","exact_three_stage_lineage":all(len(report[k])==64 for k in ("benchmark_manifest_identity","trajectory_commitment_id","trajectory_opening_receipt")),"all_twenty_four_case_horizons_recomputed":report["case_count"]==8 and report["metric_row_count"]==24,"all_three_horizons_reported":set(per)=={"1","4","8"} and all(per[h]["case_count"]==8 for h in per),"state_event_constraint_metrics_finite":all(math.isfinite(float(v)) for group in per.values() for k,v in group.items() if k!="case_count"),"independent_recomputation_exact":{k:v for k,v in report.items() if k!="long_horizon_report_id"}==expected,"per_horizon_thresholds_pass":all_per_horizon,"discounted_aggregate_passes":report["aggregate_threshold_results"]["discounted_state_rmse"],"drift_failure_not_hidden_by_aggregate":not report["aggregate_threshold_results"]["drift_amplification"] and not report["all_required_horizons_passed"] and report["metrics"]["drift_amplification_h8_over_h1"]>4,"long_horizon_family_available":report["long_horizon_metric_family_available"],"policy_semantics_attacks_refused":all(controls[k] for k in ("opening_lineage_refused","horizon_omission_refused","weight_omission_refused","discount_domain_refused","drift_floor_refused","per_horizon_threshold_omission_refused","threshold_authority_refused")),"posthoc_threshold_change_refused":controls["posthoc_threshold_change_refused"],"upstream_prediction_target_tampering_refused":controls["prediction_tamper_refused"] and controls["target_tamper_refused"],"report_package_tampering_refused":all(controls[k] for k in ("report_tamper_refused","signature_tamper_refused","manifest_tamper_refused")),"byte_deterministic_and_relocatable":deterministic and controls["relocation_verified"],"no_external_training_hardware_deployment_authority":report["fixture_only"] and not current["signature"]["production_trusted"] and not any(report[k] for k in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.long-horizon-metrics-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"long_horizon_report_id":report["long_horizon_report_id"],"case_count":8,"metric_row_count":24,"metrics":report["metrics"],"all_required_horizons_passed":report["all_required_horizons_passed"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
