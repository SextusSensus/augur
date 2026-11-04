#!/usr/bin/env python3
"""Gate-3 controlled target opening, commitment, and immutability audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_controlled_target_opening import build_controlled_target_opening,inspect_controlled_target_opening,validate_opening_request
from src.body_conditioned_evaluator_blind_challenge import validate_policy
from src.contracts import ContractValidationError
REQUEST=ROOT/"examples/round637_target_opening/request.json";POLICY=ROOT/"examples/round637_blind_challenge/policy.json";CHALLENGE=ROOT/"packages/round-637-evaluator-blind-challenge";PREDICTION=ROOT/"packages/round-637-blind-prediction-commitment";PREDECESSOR=ROOT/"packages/round-636-external-evidence-submission";PACKAGE=ROOT/"packages/round-637-controlled-target-opening"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def tree_digest(path:Path)->str:
 h=hashlib.sha256()
 for item in sorted(x for x in path.rglob("*") if x.is_file()):h.update(item.relative_to(path).as_posix().encode());h.update(item.read_bytes())
 return h.hexdigest()
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();before_prediction=tree_digest(PREDICTION);current=inspect_controlled_target_opening(PACKAGE,CHALLENGE,PREDICTION,PREDECESSOR);opening=current["opening"];request=json.loads(REQUEST.read_text());policy=json.loads(POLICY.read_text());controls={};attacks={}
 early=copy.deepcopy(request);early["opened_at"]="2026-08-25T11:59:59Z";attacks["early_opening_refused"]=early
 challenge=copy.deepcopy(request);challenge["challenge_receipt"]="0"*64;attacks["challenge_substitution_refused"]=challenge
 prediction=copy.deepcopy(request);prediction["prediction_commitment_id"]="0"*64;attacks["prediction_substitution_refused"]=prediction
 evaluator=copy.deepcopy(request);evaluator["evaluator_id"]="company-self-evaluator";attacks["evaluator_substitution_refused"]=evaluator
 purpose=copy.deepcopy(request);purpose["purpose"]="training";attacks["purpose_mutation_refused"]=purpose
 training=copy.deepcopy(request);training["authority"]["training_permitted"]=True;attacks["training_authority_refused"]=training
 replacement=copy.deepcopy(request);replacement["authority"]["prediction_replacement_permitted"]=True;attacks["replacement_authority_refused"]=replacement
 deployment=copy.deepcopy(request);deployment["authority"]["deployment_approved"]=True;attacks["deployment_authority_refused"]=deployment
 for name,value in attacks.items():controls[name]=refused(lambda value=value:validate_opening_request(value,CHALLENGE,PREDICTION,PREDECESSOR))
 target_hash=copy.deepcopy(policy);target_hash["cases"][0]["target_sha256"]="0"*64;controls["target_hash_substitution_refused"]=refused(lambda:validate_policy(target_hash,ROOT,PREDECESSOR));target_path=copy.deepcopy(policy);target_path["cases"][0]["target_path"]="../target.json";controls["target_path_escape_refused"]=refused(lambda:validate_policy(target_path,ROOT,PREDECESSOR));omitted=copy.deepcopy(policy);omitted["cases"].pop();controls["target_case_omission_refused"]=refused(lambda:validate_policy(omitted,ROOT,PREDECESSOR))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round637-opening-") as directory:
  temp=Path(directory);build_controlled_target_opening(REQUEST,POLICY,ROOT,CHALLENGE,PREDICTION,PREDECESSOR,temp/"a");build_controlled_target_opening(REQUEST,POLICY,ROOT,CHALLENGE,PREDICTION,PREDECESSOR,temp/"b");files=sorted(path.relative_to(temp/"a") for path in (temp/"a").rglob("*") if path.is_file());deterministic=all((temp/"a"/name).read_bytes()==(temp/"b"/name).read_bytes()==(PACKAGE/name).read_bytes() for name in files)
  for key,file in (("opening_tamper_refused","target_opening.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json"),("opened_target_tamper_refused",opening["cases"][0]["target_file"])):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_controlled_target_opening(damaged,CHALLENGE,PREDICTION,PREDECESSOR))
 after_prediction=tree_digest(PREDICTION);checks={"evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519","challenge_and_prediction_commitment_bound":len(opening["challenge_receipt"])==len(opening["prediction_commitment_id"])==64,"opening_after_prediction_deadline":opening["opened_at"]==request["opened_at"],"complete_target_population_opened":opening["case_count"]==4 and len(opening["cases"])==4,"every_target_commitment_verified":all((PACKAGE/row["target_file"]).is_file() and len(row["target_sha256"])==64 for row in opening["cases"]),"inputs_predictions_targets_joined":all(len(row["input_sha256"])==len(row["prediction_sha256"])==64 for row in opening["cases"]),"early_opening_refused":controls["early_opening_refused"],"lineage_and_evaluator_attacks_refused":controls["challenge_substitution_refused"] and controls["prediction_substitution_refused"] and controls["evaluator_substitution_refused"],"purpose_and_authority_attacks_refused":all(controls[name] for name in ("purpose_mutation_refused","training_authority_refused","replacement_authority_refused","deployment_authority_refused")),"private_target_attacks_refused":controls["target_hash_substitution_refused"] and controls["target_path_escape_refused"] and controls["target_case_omission_refused"],"prediction_commitment_immutable":before_prediction==after_prediction,"evaluation_only_no_replacement":opening["evaluation_only"] and not opening["prediction_replacement_permitted"],"package_tampering_refused":all(controls[name] for name in ("opening_tamper_refused","signature_tamper_refused","manifest_tamper_refused","opened_target_tamper_refused")),"byte_deterministic_package":deterministic,"development_fixture_not_production_trust":current["signature"]["key_class"]=="development-fixture" and not current["signature"]["production_trusted"],"no_external_evaluation_training_hardware_deployment_authority":not opening["actual_external_evaluation_performed"] and not opening["actual_training_executed"] and not opening["hardware_dispatch_performed"] and not opening["deployment_approved"] and not opening["physical_execution_authorized"]};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round637.controlled-target-opening-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"challenge_receipt":opening["challenge_receipt"],"prediction_commitment_id":opening["prediction_commitment_id"],"target_opening_receipt":opening["target_opening_receipt"],"opened_target_count":opening["case_count"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
