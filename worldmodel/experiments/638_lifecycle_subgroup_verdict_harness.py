#!/usr/bin/env python3
"""Gate-8 exact-evidence lifecycle, subgroup, failure-disclosure, and verdict audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_lifecycle_subgroup_verdict import paths
from src.body_conditioned_lifecycle_subgroup_verdict import build_lifecycle_subgroup_verdict,inspect_lifecycle_subgroup_verdict,validate_policy
from src.contracts import ContractValidationError
POLICY=ROOT/"examples/round638_lifecycle_subgroup_verdict/policy.json";EVIDENCE=ROOT/"data";PACKAGE=ROOT/"packages/round-638-lifecycle-subgroup-verdict"
CAUSAL,COUNTER,LONG,UNCERTAINTY,PHYSICS=paths(ROOT)
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def inspect(package:Path,policy:Path=POLICY,evidence:Path=EVIDENCE,long_args:tuple[Path,...]=LONG)->dict[str,Any]:return inspect_lifecycle_subgroup_verdict(package,policy,evidence,CAUSAL,COUNTER,long_args,UNCERTAINTY,PHYSICS)
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect(PACKAGE);report=current["report"];policy=json.loads(POLICY.read_text());controls={};mutations={}
    value=copy.deepcopy(policy);value["gate_evidence_identities"]["gate_5"]="0"*64;mutations["evidence_identity_substitution_refused"]=value
    value=copy.deepcopy(policy);value["required_roles"].pop();mutations["role_omission_refused"]=value
    value=copy.deepcopy(policy);value["required_embodiments"].pop();mutations["embodiment_omission_refused"]=value
    value=copy.deepcopy(policy);value["required_regimes"].pop();mutations["regime_omission_refused"]=value
    value=copy.deepcopy(policy);value["required_horizons"].pop();mutations["horizon_omission_refused"]=value
    value=copy.deepcopy(policy);value["required_failure_disclosures"].pop();mutations["failure_disclosure_omission_refused"]=value
    value=copy.deepcopy(policy);value["authority"]["self_promotion_permitted"]=True;mutations["self_promotion_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_policy(value,EVIDENCE))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-verdict-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_lifecycle_subgroup_verdict(POLICY,EVIDENCE,CAUSAL,COUNTER,LONG,UNCERTAINTY,PHYSICS,first);build_lifecycle_subgroup_verdict(POLICY,EVIDENCE,CAUSAL,COUNTER,LONG,UNCERTAINTY,PHYSICS,second);names=sorted(f.relative_to(first) for f in first.rglob("*") if f.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        damaged_evidence=temp/"evidence";shutil.copytree(EVIDENCE,damaged_evidence);file=damaged_evidence/"round-638-long-horizon-metrics-evidence.json";value=json.loads(file.read_text());value["all_required_horizons_passed"]=True;file.write_text(json.dumps(value));controls["evidence_tamper_refused"]=refused(lambda:inspect(PACKAGE,evidence=damaged_evidence))
        damaged_long=temp/"long";shutil.copytree(LONG[0],damaged_long);(damaged_long/"long_horizon_report.json").write_bytes(b"bad");long_args=(damaged_long,*LONG[1:]);controls["upstream_report_tamper_refused"]=refused(lambda:inspect(PACKAGE,long_args=long_args))
        for key,file in (("verdict_tamper_refused","lifecycle_subgroup_verdict.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect(relocated)["report"]==report
    lifecycle=report["lifecycle"];coverage=report["subgroup_coverage"]
    checks={"development_evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519" and current["signature"]["key_class"]=="development-fixture","all_seven_exact_evidence_identities_bound":len(report["gate_evidence_identities"])==7 and all(len(v)==64 for v in report["gate_evidence_identities"].values()),"calibration_test_causal_groups_disjoint":lifecycle["causal_group_disjoint"] and lifecycle["whole_group_role_assignment"] and lifecycle["calibration_group_count"]==2 and lifecycle["test_group_count"]==2,"zero_post_test_updates":lifecycle["threshold_updates_after_test_open"]==0 and lifecycle["model_updates_after_test_open"]==0,"all_required_subgroups_present":report["subgroup_coverage_complete"] and all(v>0 for axis in coverage.values() for v in axis.values()),"exact_three_failures_preserved":report["failed_subgroups"]==["long_horizon_drift","h8_obstacle_uncertainty_sharpness","h1_uncertainty_selective_risk"],"counterfactual_pass_and_other_failures_separate":report["counterfactual_metrics_passed"] and report["fixture_physics_requirements_passed"] and not report["long_horizon_requirements_passed"] and not report["uncertainty_requirements_passed"],"fail_closed_revision_verdict":report["verdict"]=="request_model_revision" and report["qualified_scope"]=="not-qualified","complete_six_open_requirements":len(report["open_requirements"])==6 and "trained_external_checkpoint" in report["open_requirements"] and "calibrated_physics_context" in report["open_requirements"],"policy_population_and_failure_attacks_refused":all(controls[k] for k in ("evidence_identity_substitution_refused","role_omission_refused","embodiment_omission_refused","regime_omission_refused","horizon_omission_refused","failure_disclosure_omission_refused")),"self_promotion_refused":controls["self_promotion_refused"],"evidence_and_upstream_tampering_refused":controls["evidence_tamper_refused"] and controls["upstream_report_tamper_refused"],"verdict_package_tampering_refused":all(controls[k] for k in ("verdict_tamper_refused","signature_tamper_refused","manifest_tamper_refused")),"byte_deterministic_and_relocatable":deterministic and controls["relocation_verified"],"fixture_not_external_or_hardware_context":report["fixture_only"] and not report["actual_external_evaluation_performed"] and not report["calibrated_hardware_context"],"no_training_hardware_deployment_actuation_authority":not any(report[k] for k in ("actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.lifecycle-subgroup-verdict-evidence.v1","status":"pass","seal_gate":8,"seal_gate_closed":True,"lifecycle_subgroup_verdict_id":report["lifecycle_subgroup_verdict_id"],"verdict":report["verdict"],"qualified_scope":report["qualified_scope"],"failed_subgroups":report["failed_subgroups"],"open_requirements":report["open_requirements"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
