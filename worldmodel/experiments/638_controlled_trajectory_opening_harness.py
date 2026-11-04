#!/usr/bin/env python3
"""Gate-3 post-commitment target opening, hash, lineage, and tamper audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_controlled_trajectory_opening import build_controlled_trajectory_opening,inspect_controlled_trajectory_opening,validate_request,validate_targets
from src.contracts import ContractValidationError
REQUEST=ROOT/"examples/round638_trajectory_opening/request.json";TARGETS=ROOT/"examples/round638_trajectory_targets/targets.json";CAUSAL=ROOT/"packages/round-638-causal-episode-manifest";COMMITMENT=ROOT/"packages/round-638-blind-trajectory-commitment";PACKAGE=ROOT/"packages/round-638-controlled-trajectory-opening"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def tree_hash(path:Path)->str:
    h=hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):h.update(str(file.relative_to(path)).replace("\\","/").encode()+b"\0"+file.read_bytes())
    return h.hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect_controlled_trajectory_opening(PACKAGE,REQUEST,CAUSAL,COMMITMENT);opening=current["opening"];request=json.loads(REQUEST.read_text());targets=json.loads(TARGETS.read_text());controls={}
    early=copy.deepcopy(request);early["opened_at"]="2026-08-18T11:59:59Z";controls["early_opening_refused"]=refused(lambda:validate_request(early,CAUSAL,COMMITMENT))
    lineage=copy.deepcopy(request);lineage["trajectory_commitment_id"]="0"*64;controls["commitment_substitution_refused"]=refused(lambda:validate_request(lineage,CAUSAL,COMMITMENT))
    authority=copy.deepcopy(request);authority["authority"]["training_permitted"]=True;controls["authority_escalation_refused"]=refused(lambda:validate_request(authority,CAUSAL,COMMITMENT))
    missing=copy.deepcopy(targets);missing["cases"].pop();controls["target_case_omission_refused"]=refused(lambda:validate_targets(missing,CAUSAL))
    horizon=copy.deepcopy(targets);horizon["cases"][0]["trajectory"].pop();controls["target_horizon_omission_refused"]=refused(lambda:validate_targets(horizon,CAUSAL))
    changed=copy.deepcopy(targets);changed["cases"][0]["trajectory"][0]["state"][0]+=0.001;controls["target_commitment_mismatch_refused"]=refused(lambda:validate_targets(changed,CAUSAL))
    before=tree_hash(COMMITMENT)
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-opening-") as directory:
        temp=Path(directory);x=temp/"x";y=temp/"y";build_controlled_trajectory_opening(REQUEST,TARGETS,CAUSAL,COMMITMENT,x);build_controlled_trajectory_opening(REQUEST,TARGETS,CAUSAL,COMMITMENT,y);names=sorted(f.relative_to(x) for f in x.rglob("*") if f.is_file());deterministic=all((x/n).read_bytes()==(y/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        for key,file in (("opening_tamper_refused","opening.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json"),("target_tamper_refused","targets/arm-contact-cal-a/h1.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_controlled_trajectory_opening(damaged,REQUEST,CAUSAL,COMMITMENT))
        relocated=temp/"deep"/"relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect_controlled_trajectory_opening(relocated,REQUEST,CAUSAL,COMMITMENT)["opening"]==opening
    after=tree_hash(COMMITMENT)
    checks={"development_evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519" and current["signature"]["key_class"]=="development-fixture","opening_after_commitment":opening["opened_at"]>"2026-08-18T12:00:00Z","all_twenty_four_targets_opened":opening["target_count"]==24 and len(opening["targets"])==24,"all_target_commitments_verified":opening["all_commitments_verified"],"exact_manifest_and_prediction_lineage":opening["benchmark_manifest_identity"]=="167e6900f9b2db535d4ea2aa1935132fc8ee03f6297493ce9f813b82ce40f5ed" and opening["trajectory_commitment_id"]=="cf6d93b5770aef83c9bbb879c11cb7158c196ee38593fa1b5e995683f7aafa3a","prediction_package_byte_immutable":before==after and not opening["prediction_package_mutated"],"early_opening_refused":controls["early_opening_refused"],"lineage_and_authority_attacks_refused":controls["commitment_substitution_refused"] and controls["authority_escalation_refused"],"target_population_attacks_refused":controls["target_case_omission_refused"] and controls["target_horizon_omission_refused"],"target_commitment_mismatch_refused":controls["target_commitment_mismatch_refused"],"opening_package_tampering_refused":all(controls[k] for k in ("opening_tamper_refused","signature_tamper_refused","manifest_tamper_refused","target_tamper_refused")),"byte_deterministic_package":deterministic,"deep_relocation_verified":controls["relocation_verified"],"fixture_not_external_evidence":opening["fixture_only"] and not current["signature"]["production_trusted"],"evaluation_only_no_training_or_replacement":opening["authority"]["evaluation_only"] and not opening["authority"]["training_permitted"] and not opening["authority"]["prediction_replacement_permitted"],"no_external_training_hardware_deployment_authority":not any(opening[k] for k in ("actual_external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.controlled-trajectory-opening-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"trajectory_opening_receipt":opening["trajectory_opening_receipt"],"target_count":24,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
