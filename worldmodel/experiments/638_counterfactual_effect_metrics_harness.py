#!/usr/bin/env python3
"""Gate-4 independent signed paired-intervention effect metric audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_counterfactual_effect_metrics import build_counterfactual_effect_report,inspect_counterfactual_effect_report,recompute,validate_policy
from src.contracts import ContractValidationError
POLICY=ROOT/"examples/round638_counterfactual_metrics/policy.json";CAUSAL=ROOT/"packages/round-638-causal-episode-manifest";COMMITMENT=ROOT/"packages/round-638-blind-trajectory-commitment";OPENING=ROOT/"packages/round-638-controlled-trajectory-opening";REQUEST=ROOT/"examples/round638_trajectory_opening/request.json";PACKAGE=ROOT/"packages/round-638-counterfactual-effect-metrics"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def inspect(package:Path,policy:Path=POLICY,commitment:Path=COMMITMENT,opening:Path=OPENING)->dict[str,Any]:return inspect_counterfactual_effect_report(package,policy,CAUSAL,commitment,opening,REQUEST)
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect(PACKAGE);report=current["report"];policy=json.loads(POLICY.read_text());controls={};mutations={}
    value=copy.deepcopy(policy);value["trajectory_opening_receipt"]="0"*64;mutations["opening_lineage_refused"]=value
    value=copy.deepcopy(policy);value["effect_orientation"]="second_minus_first";mutations["orientation_change_refused"]=value
    value=copy.deepcopy(policy);value["state_weights"].pop();mutations["weight_omission_refused"]=value
    value=copy.deepcopy(policy);value["horizons"]=[1,8];mutations["horizon_omission_refused"]=value
    value=copy.deepcopy(policy);value["zero_norm_epsilon"]=-1;mutations["epsilon_domain_refused"]=value
    value=copy.deepcopy(policy);value["thresholds"]["maximum_weighted_effect_rmse"]=-1;mutations["threshold_domain_refused"]=value
    value=copy.deepcopy(policy);value["authority"]["threshold_updates_permitted"]=True;mutations["posthoc_threshold_authority_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_policy(value,CAUSAL,COMMITMENT,OPENING,REQUEST))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-counterfactual-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_counterfactual_effect_report(POLICY,CAUSAL,COMMITMENT,OPENING,REQUEST,first);build_counterfactual_effect_report(POLICY,CAUSAL,COMMITMENT,OPENING,REQUEST,second);names=sorted(f.relative_to(first) for f in first.rglob("*") if f.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        changed=copy.deepcopy(policy);changed["thresholds"]["maximum_weighted_effect_rmse"]=0.001;changed_path=temp/"changed.json";changed_path.write_text(json.dumps(changed));controls["posthoc_threshold_change_refused"]=refused(lambda:inspect(PACKAGE,changed_path))
        damaged_prediction=temp/"prediction";shutil.copytree(COMMITMENT,damaged_prediction);(damaged_prediction/"trajectory_commitment.json").write_bytes(b"bad");controls["prediction_tamper_refused"]=refused(lambda:inspect(PACKAGE,commitment=damaged_prediction))
        damaged_opening=temp/"opening";shutil.copytree(OPENING,damaged_opening);(damaged_opening/"targets/arm-contact-cal-a/h1.json").write_bytes(b"bad");controls["target_tamper_refused"]=refused(lambda:inspect(PACKAGE,opening=damaged_opening))
        for key,file in (("report_tamper_refused","counterfactual_report.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect(relocated)["report"]==report
    expected=recompute(policy,CAUSAL,COMMITMENT,OPENING,REQUEST);rows=report["per_effect"]
    checks={"development_evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519" and current["signature"]["key_class"]=="development-fixture","exact_three_stage_lineage":all(len(report[k])==64 for k in ("benchmark_manifest_identity","trajectory_commitment_id","trajectory_opening_receipt")),"four_causal_pairs_recomputed":report["causal_pair_count"]==4,"all_twelve_pair_horizon_effects_recomputed":report["effect_row_count"]==12 and len(rows)==12,"signed_effect_vectors_complete":all(len(row["predicted_effect"])==4 and len(row["target_effect"])==4 for row in rows),"independent_recomputation_exact":{k:v for k,v in report.items() if k!="counterfactual_report_id"}==expected,"metrics_finite_and_bounded":all(math.isfinite(float(v)) for v in report["metrics"].values()) and -1<=report["metrics"]["direction_agreement"]<=1,"available_thresholds_pass":report["available_thresholds_passed"] and all(report["threshold_results"].values()),"counterfactual_family_available":report["counterfactual_metric_family_available"],"policy_semantics_attacks_refused":all(controls[k] for k in ("opening_lineage_refused","orientation_change_refused","weight_omission_refused","horizon_omission_refused","epsilon_domain_refused","threshold_domain_refused","posthoc_threshold_authority_refused")),"posthoc_threshold_change_refused":controls["posthoc_threshold_change_refused"],"upstream_prediction_target_tampering_refused":controls["prediction_tamper_refused"] and controls["target_tamper_refused"],"report_package_tampering_refused":all(controls[k] for k in ("report_tamper_refused","signature_tamper_refused","manifest_tamper_refused")),"byte_deterministic_and_relocatable":deterministic and controls["relocation_verified"],"fixture_not_external_evidence":report["fixture_only"] and not current["signature"]["production_trusted"],"no_external_training_hardware_deployment_authority":not any(report[k] for k in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.counterfactual-effect-metrics-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"counterfactual_report_id":report["counterfactual_report_id"],"causal_pair_count":4,"effect_row_count":12,"metrics":report["metrics"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
