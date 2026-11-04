#!/usr/bin/env python3
"""Gate-2 checkpoint payload, step, recipe, parent, claim, and tamper audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_external_checkpoint_lineage import CHECKPOINT_ARGS
from src.body_conditioned_external_checkpoint_lineage import build_checkpoint_qualification_package,inspect_authoritative_checkpoint,inspect_checkpoint_qualification_package,qualify_checkpoint_lineage
from src.body_conditioned_external_evidence_intake import inspect_external_submission_package
from src.contracts import ContractValidationError
SUBMISSION=ROOT/"packages/round-636-external-evidence-submission";TRUST=ROOT/"examples/round636_external_submission/trust.json";PACKAGE=ROOT/"packages/round-636-external-checkpoint-qualification"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect_checkpoint_qualification_package(PACKAGE,SUBMISSION,TRUST,CHECKPOINT_ARGS);value=current["checkpoint_qualification"];submission=inspect_external_submission_package(SUBMISSION,TRUST)["submission"];checkpoint=inspect_authoritative_checkpoint(*CHECKPOINT_ARGS);controls={}
 forged=copy.deepcopy(submission);forged["checkpoint_state"]="trained_external";forged["claims"]["training_executed"]=True;controls["trained_relabel_refused"]=refused(lambda:qualify_checkpoint_lineage(forged,checkpoint));wrong_id={**submission,"checkpoint_id":"0"*64};controls["checkpoint_substitution_refused"]=refused(lambda:qualify_checkpoint_lineage(wrong_id,checkpoint));claim={**submission,"claims":{**submission["claims"],"training_executed":True}};controls["training_claim_refused"]=refused(lambda:qualify_checkpoint_lineage(claim,checkpoint))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round636-checkpoint-") as directory:
  temp=Path(directory);a=build_checkpoint_qualification_package(SUBMISSION,TRUST,CHECKPOINT_ARGS,temp/"a");b=build_checkpoint_qualification_package(SUBMISSION,TRUST,CHECKPOINT_ARGS,temp/"b");deterministic=all((temp/"a"/x.name).read_bytes()==(temp/"b"/x.name).read_bytes()==(PACKAGE/x.name).read_bytes() for x in (temp/"a").iterdir())
  for key,file in (("metadata_tamper_refused","checkpoint.json"),("model_tamper_refused","model.safetensors"),("metrics_tamper_refused","metrics.jsonl"),("status_source_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(CHECKPOINT_ARGS[0],damaged);(damaged/file).write_bytes(b"bad");args2=(damaged,*CHECKPOINT_ARGS[1:]);controls[key]=refused(lambda args2=args2:inspect_authoritative_checkpoint(*args2))
  for key,file in (("qualification_tamper_refused","checkpoint_qualification.json"),("status_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_checkpoint_qualification_package(damaged,SUBMISSION,TRUST,CHECKPOINT_ARGS))
 zero=hashlib.sha256(b"").hexdigest();checks={"submission_lineage_bound":value["parent_submission_id"]==submission["submission_id"],"checkpoint_and_run_bound":value["checkpoint_id"]==checkpoint["checkpoint_id"] and value["run_id"]==checkpoint["run_id"],"recipe_bundle_normalization_bound":all(value[name]==checkpoint[name] for name in ("bundle_id","compiled_recipe_id","normalization_id")),"sampler_optimizer_bound":value["sampler_id"]==checkpoint["sampler_id"] and value["optimizer_state_id"]==checkpoint["optimizer_state_id"],"all_payload_receipts_bound":value["payload_receipts"]==checkpoint["payloads"],"zero_sequence_and_parent_explicit":value["checkpoint_sequence"]==0 and value["parent_checkpoint_id"]=="0"*64,"zero_training_state_explicit":value["optimizer_step"]==0 and value["scheduler_step"]==0 and value["dataset_rows_consumed_for_training"]==0 and value["backward_calls"]==0,"empty_metrics_explicit":not value["metrics_history_present"] and value["payload_receipts"]["metrics.jsonl"]==zero,"initialized_classification_honest":value["checkpoint_classification"]=="initialized_fixture" and not value["training_lineage_complete"],"additional_training_evidence_required":value["qualification_status"]=="additional_training_evidence_required","trained_relabel_and_claim_refused":controls["trained_relabel_refused"] and controls["training_claim_refused"],"checkpoint_substitution_refused":controls["checkpoint_substitution_refused"],"source_payload_and_state_attacks_refused":all(controls[name] for name in ("metadata_tamper_refused","model_tamper_refused","metrics_tamper_refused","status_source_tamper_refused")),"qualification_package_attacks_refused":controls["qualification_tamper_refused"] and controls["status_tamper_refused"],"byte_deterministic_package":deterministic,"no_training_hardware_deployment_authority":not value["training_lineage_complete"] and not value["qualified_for_deployment"] and not value["hardware_dispatch_performed"] and not value["physical_execution_authorized"]};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round636.external-checkpoint-lineage-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"checkpoint_qualification_id":value["checkpoint_qualification_id"],"checkpoint_classification":value["checkpoint_classification"],"qualification_status":value["qualification_status"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"optimizer_steps":0,"dataset_rows_consumed_for_training":0,"hardware_dispatch_performed":False,"qualified_for_deployment":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
