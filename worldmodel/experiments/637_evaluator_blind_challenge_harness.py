#!/usr/bin/env python3
"""Gate-1 evaluator-owned blind challenge issuance audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_evaluator_blind_challenge import build_evaluator_blind_challenge,inspect_evaluator_blind_challenge,validate_policy
from src.contracts import ContractValidationError
POLICY=ROOT/"examples/round637_blind_challenge/policy.json";PREDECESSOR=ROOT/"packages/round-636-external-evidence-submission";PACKAGE=ROOT/"packages/round-637-evaluator-blind-challenge"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect_evaluator_blind_challenge(PACKAGE);challenge=current["challenge"];policy=json.loads(POLICY.read_text());controls={}
 attacks={}
 missing=copy.deepcopy(policy);missing["cases"].pop();attacks["case_omission_refused"]=missing
 duplicate=copy.deepcopy(policy);duplicate["cases"][1]["case_id"]=duplicate["cases"][0]["case_id"];attacks["duplicate_case_refused"]=duplicate
 input_hash=copy.deepcopy(policy);input_hash["cases"][0]["input_sha256"]="0"*64;attacks["input_substitution_refused"]=input_hash
 target_hash=copy.deepcopy(policy);target_hash["cases"][0]["target_sha256"]="0"*64;attacks["target_commitment_substitution_refused"]=target_hash
 deadline=copy.deepcopy(policy);deadline["prediction_deadline"]=deadline["issued_at"];attacks["nonfuture_deadline_refused"]=deadline
 authority=copy.deepcopy(policy);authority["authority"]["targets_may_be_disclosed"]=True;attacks["target_disclosure_authority_refused"]=authority
 training=copy.deepcopy(policy);training["authority"]["training_permitted"]=True;attacks["training_authority_refused"]=training
 lineage=copy.deepcopy(policy);lineage["candidate_submission_id"]="0"*64;attacks["candidate_lineage_refused"]=lineage
 for name,value in attacks.items():controls[name]=refused(lambda value=value:validate_policy(value,ROOT,PREDECESSOR))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round637-challenge-") as directory:
  temp=Path(directory);a=build_evaluator_blind_challenge(POLICY,ROOT,PREDECESSOR,temp/"a");b=build_evaluator_blind_challenge(POLICY,ROOT,PREDECESSOR,temp/"b");files=sorted(path.relative_to(temp/"a") for path in (temp/"a").rglob("*") if path.is_file());deterministic=all((temp/"a"/name).read_bytes()==(temp/"b"/name).read_bytes()==(PACKAGE/name).read_bytes() for name in files)
  for key,file in (("challenge_tamper_refused","challenge.json"),("signature_tamper_refused","signature.json"),("manifest_tamper_refused","artifact_manifest.json"),("input_tamper_refused",challenge["cases"][0]["input_file"])):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_evaluator_blind_challenge(damaged))
 target_bytes=[(ROOT/row["target_path"]).read_bytes() for row in policy["cases"]];package_bytes=[path.read_bytes() for path in PACKAGE.rglob("*") if path.is_file()];no_target_bytes=all(target not in package_bytes for target in target_bytes);no_target_paths=all(row["target_path"].encode() not in payload for row in policy["cases"] for payload in package_bytes)
 checks={"evaluator_signature_verified":current["signature"]["algorithm"]=="Ed25519","candidate_submission_bound":challenge["candidate_submission_id"]==policy["candidate_submission_id"],"complete_case_population_bound":challenge["case_count"]==len(policy["cases"])==4,"unique_ordered_case_ids":[row["case_id"] for row in challenge["cases"]]==sorted({row["case_id"] for row in challenge["cases"]}),"two_embodiments_bound":challenge["embodiment_ids"]==["reference-arm-v1","reference-mobile-v1"],"required_strata_bound":challenge["strata"]==["contact","free_motion","obstacle"],"all_inputs_receipted":all((PACKAGE/row["input_file"]).is_file() for row in challenge["cases"]),"targets_committed_not_included":all(len(row["target_commitment_sha256"])==64 for row in challenge["cases"]) and not challenge["targets_included"] and no_target_bytes,"target_paths_not_disclosed":not challenge["target_paths_disclosed"] and no_target_paths and all("target_path" not in row for row in challenge["cases"]),"case_selection_attacks_refused":controls["case_omission_refused"] and controls["duplicate_case_refused"],"content_substitution_attacks_refused":controls["input_substitution_refused"] and controls["target_commitment_substitution_refused"],"time_and_lineage_attacks_refused":controls["nonfuture_deadline_refused"] and controls["candidate_lineage_refused"],"authority_escalation_refused":controls["target_disclosure_authority_refused"] and controls["training_authority_refused"],"package_tampering_refused":all(controls[name] for name in ("challenge_tamper_refused","signature_tamper_refused","manifest_tamper_refused","input_tamper_refused")),"byte_deterministic_package":deterministic,"fixture_only_no_training_hardware_deployment_authority":challenge["fixture_evidence_only"] and not challenge["actual_training_executed"] and not challenge["hardware_dispatch_performed"] and not challenge["deployment_approved"] and not challenge["physical_execution_authorized"]};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round637.evaluator-blind-challenge-evidence.v1","status":"pass","seal_gate":1,"seal_gate_closed":True,"challenge_receipt":challenge["challenge_receipt"],"candidate_submission_id":challenge["candidate_submission_id"],"case_count":challenge["case_count"],"target_count_in_package":0,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
