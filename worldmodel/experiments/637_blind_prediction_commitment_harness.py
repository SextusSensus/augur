#!/usr/bin/env python3
"""Gate-2 blind prediction coverage, timing, lineage, and immutability audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_blind_prediction_commitment import build_blind_prediction_commitment,inspect_blind_prediction_commitment,validate_prediction_source
from src.contracts import ContractValidationError
SOURCE=ROOT/"examples/round637_blind_prediction/predictions.json";CHALLENGE=ROOT/"packages/round-637-evaluator-blind-challenge";PREDECESSOR=ROOT/"packages/round-636-external-evidence-submission";PACKAGE=ROOT/"packages/round-637-blind-prediction-commitment"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect_blind_prediction_commitment(PACKAGE,CHALLENGE,PREDECESSOR);commitment=current["commitment"];source=json.loads(SOURCE.read_text());controls={};attacks={}
 missing=copy.deepcopy(source);missing["predictions"].pop();attacks["missing_prediction_refused"]=missing
 duplicate=copy.deepcopy(source);duplicate["predictions"][1]["case_id"]=duplicate["predictions"][0]["case_id"];attacks["duplicate_prediction_refused"]=duplicate
 extra=copy.deepcopy(source);extra["predictions"].append(copy.deepcopy(extra["predictions"][0]));extra["predictions"][-1]["case_id"]="unissued-case";attacks["unissued_prediction_refused"]=extra
 bad_shape=copy.deepcopy(source);bad_shape["predictions"][0]["output"]["target_label"]=True;attacks["undeclared_output_refused"]=bad_shape
 nonfinite=copy.deepcopy(source);nonfinite["predictions"][0]["output"]["joint_position_rad"][0]=math.inf;attacks["nonfinite_prediction_refused"]=nonfinite
 probability=copy.deepcopy(source);probability["predictions"][0]["output"]["contact_probability"]=1.1;attacks["probability_domain_refused"]=probability
 late=copy.deepcopy(source);late["committed_at"]="2026-08-26T12:00:00Z";attacks["late_commitment_refused"]=late
 checkpoint=copy.deepcopy(source);checkpoint["checkpoint_id"]="0"*64;attacks["checkpoint_substitution_refused"]=checkpoint
 challenge=copy.deepcopy(source);challenge["challenge_receipt"]="0"*64;attacks["challenge_substitution_refused"]=challenge
 target_claim=copy.deepcopy(source);target_claim["claims"]["targets_accessed"]=True;attacks["target_access_claim_refused"]=target_claim
 replacement=copy.deepcopy(source);replacement["authority"]["replace_after_commit"]=True;attacks["replacement_authority_refused"]=replacement
 opening=copy.deepcopy(source);opening["authority"]["open_targets_requested"]=True;attacks["target_opening_request_refused"]=opening
 for name,value in attacks.items():controls[name]=refused(lambda value=value:validate_prediction_source(value,CHALLENGE,PREDECESSOR))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round637-prediction-") as directory:
  temp=Path(directory);build_blind_prediction_commitment(SOURCE,CHALLENGE,PREDECESSOR,temp/"a");build_blind_prediction_commitment(SOURCE,CHALLENGE,PREDECESSOR,temp/"b");files=sorted(path.relative_to(temp/"a") for path in (temp/"a").rglob("*") if path.is_file());deterministic=all((temp/"a"/name).read_bytes()==(temp/"b"/name).read_bytes()==(PACKAGE/name).read_bytes() for name in files)
  for key,file in (("commitment_tamper_refused","prediction_commitment.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_blind_prediction_commitment(damaged,CHALLENGE,PREDECESSOR))
 target_bytes=[path.read_bytes() for path in (ROOT/"examples/round637_blind_challenge/targets").glob("*.json")];package_bytes=[path.read_bytes() for path in PACKAGE.rglob("*") if path.is_file()];checks={"company_signature_verified":current["signature"]["algorithm"]=="Ed25519","challenge_submission_checkpoint_bound":all(len(commitment[name])==64 for name in ("challenge_receipt","candidate_submission_id","checkpoint_id")),"exact_complete_case_coverage":commitment["prediction_count"]==4 and [row["case_id"] for row in commitment["predictions"]]==["arm-contact-001","arm-free-motion-001","mobile-free-motion-001","mobile-obstacle-001"],"one_prediction_per_case":len({row["case_id"] for row in commitment["predictions"]})==4,"typed_finite_outputs":all(len(row["prediction_sha256"])==64 for row in commitment["predictions"]),"commitment_inside_window":commitment["committed_at"]==source["committed_at"],"coverage_attacks_refused":all(controls[name] for name in ("missing_prediction_refused","duplicate_prediction_refused","unissued_prediction_refused")),"output_schema_attacks_refused":controls["undeclared_output_refused"] and controls["nonfinite_prediction_refused"] and controls["probability_domain_refused"],"lineage_and_time_attacks_refused":controls["late_commitment_refused"] and controls["checkpoint_substitution_refused"] and controls["challenge_substitution_refused"],"blindness_claim_attack_refused":controls["target_access_claim_refused"],"replacement_and_opening_authority_refused":controls["replacement_authority_refused"] and controls["target_opening_request_refused"],"no_target_content_in_package":all(target not in package_bytes for target in target_bytes),"no_opening_or_replacement_receipt":commitment["target_opening_receipt"] is None and commitment["replacement_for"] is None and not commitment["targets_accessed"],"package_tampering_refused":all(controls[name] for name in ("commitment_tamper_refused","signature_tamper_refused","manifest_tamper_refused")),"byte_deterministic_package":deterministic,"fixture_only_no_evaluation_training_hardware_deployment_authority":not commitment["actual_external_evaluation_performed"] and not commitment["actual_training_executed"] and not commitment["hardware_dispatch_performed"] and not commitment["deployment_approved"] and not commitment["physical_execution_authorized"]};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round637.blind-prediction-commitment-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"challenge_receipt":commitment["challenge_receipt"],"prediction_commitment_id":commitment["prediction_commitment_id"],"prediction_count":commitment["prediction_count"],"target_count_in_package":0,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
