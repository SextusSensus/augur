#!/usr/bin/env python3
"""Gate-2 blind recurrent trajectory completeness, lineage, and tamper audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_blind_trajectory_commitment import build_blind_trajectory_commitment,inspect_blind_trajectory_commitment,validate_submission
from src.contracts import ContractValidationError
SOURCE=ROOT/"examples/round638_blind_trajectory_commitment/predictions.json";CAUSAL=ROOT/"packages/round-638-causal-episode-manifest";PACKAGE=ROOT/"packages/round-638-blind-trajectory-commitment";EXPECTED="167e6900f9b2db535d4ea2aa1935132fc8ee03f6297493ce9f813b82ce40f5ed"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect_blind_trajectory_commitment(PACKAGE,CAUSAL);commitment=current["commitment"];source=json.loads(SOURCE.read_text());controls={};mutations={}
    value=copy.deepcopy(source);value["predictions"].pop();mutations["case_omission_refused"]=value
    value=copy.deepcopy(source);value["predictions"][1]["case_id"]=value["predictions"][0]["case_id"];mutations["case_duplication_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["action_sequence_receipt"]="0"*64;mutations["action_lineage_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"].pop();mutations["horizon_omission_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"].reverse();mutations["horizon_order_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"][0]["state"][0]=math.nan;mutations["nonfinite_state_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"][0]["contact_probability"]=1.1;mutations["probability_domain_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"][0]["epistemic_radius"]=-0.1;mutations["uncertainty_domain_refused"]=value
    value=copy.deepcopy(source);value["predictions"][0]["trajectory"][0]["target"]=[0];mutations["target_access_refused"]=value
    value=copy.deepcopy(source);value["authority"]["prediction_replacement_permitted"]=True;mutations["replacement_authority_refused"]=value
    value=copy.deepcopy(source);value["benchmark_manifest_identity"]="0"*64;mutations["benchmark_substitution_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_submission(value,CAUSAL))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-trajectory-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_blind_trajectory_commitment(SOURCE,CAUSAL,first);build_blind_trajectory_commitment(SOURCE,CAUSAL,second);names=sorted(p.relative_to(first) for p in first.rglob("*") if p.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        for key,file in (("commitment_tamper_refused","trajectory_commitment.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_blind_trajectory_commitment(damaged,CAUSAL))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect_blind_trajectory_commitment(relocated,CAUSAL)["commitment"]==commitment
    points=[point for prediction in commitment["predictions"] for point in prediction["trajectory"]]
    checks={
      "development_signature_verified":current["signature"]["algorithm"]=="Ed25519" and current["signature"]["key_class"]=="development-fixture",
      "all_eight_cases_committed":commitment["prediction_count"]==8,
      "all_twenty_four_horizon_points_committed":commitment["trajectory_point_count"]==24,
      "exact_manifest_lineage":commitment["benchmark_manifest_identity"]==EXPECTED,
      "complete_finite_state_predictions":all(len(p["state"])==6 and all(math.isfinite(float(v)) for v in p["state"]) for p in points),
      "complete_probability_and_uncertainty_predictions":all(0<=p["contact_probability"]<=1 and 0<=p["constraint_probability"]<=1 and p["epistemic_radius"]>=0 and p["aleatoric_scale"]>=0 for p in points),
      "case_and_action_attacks_refused":all(controls[k] for k in ("case_omission_refused","case_duplication_refused","action_lineage_refused")),
      "horizon_attacks_refused":controls["horizon_omission_refused"] and controls["horizon_order_refused"],
      "numeric_domain_attacks_refused":all(controls[k] for k in ("nonfinite_state_refused","probability_domain_refused","uncertainty_domain_refused")),
      "target_access_refused":controls["target_access_refused"] and commitment["target_bytes_accessed"]==0,
      "replacement_and_lineage_attacks_refused":controls["replacement_authority_refused"] and controls["benchmark_substitution_refused"],
      "package_tampering_refused":all(controls[k] for k in ("commitment_tamper_refused","signature_tamper_refused","manifest_tamper_refused")),
      "byte_deterministic_package":deterministic,"deep_relocation_verified":controls["relocation_verified"],
      "fixture_not_external_evidence":commitment["fixture_only"] and not current["signature"]["production_trusted"],
      "no_external_training_hardware_deployment_authority":not any(commitment[k] for k in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.blind-trajectory-commitment-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"trajectory_commitment_id":commitment["trajectory_commitment_id"],"prediction_count":8,"trajectory_point_count":24,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
