#!/usr/bin/env python3
"""Gate-9 one-file workflow, nested receipt, relocation, and authority audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_independent_collection_workflow import build_independent_collection_workflow,inspect_independent_collection_workflow,validate_workflow_source
from src.contracts import ContractValidationError
SOURCE=ROOT/"examples/round637_collection_workflow/workflow.json";PACKAGE=ROOT/"packages/round-637-independent-collection-workflow"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect_independent_collection_workflow(PACKAGE);source=json.loads(SOURCE.read_text());controls={};attacks={}
 omitted=copy.deepcopy(source);omitted["stages"].pop();attacks["stage_omission_refused"]=omitted
 reorder=copy.deepcopy(source);reorder["stages"][0],reorder["stages"][1]=reorder["stages"][1],reorder["stages"][0];attacks["stage_reorder_refused"]=reorder
 traversal=copy.deepcopy(source);traversal["stages"][0]["package_path"]="../outside";attacks["path_traversal_refused"]=traversal
 identity=copy.deepcopy(source);identity["stages"][0]["identity"]="0"*64;attacks["stage_identity_substitution_refused"]=identity
 evidence=copy.deepcopy(source);evidence["stages"][0]["evidence_identity"]="0"*64;attacks["evidence_identity_substitution_refused"]=evidence
 operation=copy.deepcopy(source);operation["operations"].pop();attacks["operation_omission_refused"]=operation
 training=copy.deepcopy(source);training["authority"]["training_permitted"]=True;attacks["training_authority_refused"]=training
 network=copy.deepcopy(source);network["authority"]["network_access_permitted"]=True;attacks["network_authority_refused"]=network
 device=copy.deepcopy(source);device["authority"]["device_access_permitted"]=True;attacks["device_authority_refused"]=device
 for name,value in attacks.items():controls[name]=refused(lambda value=value:validate_workflow_source(value,ROOT))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round637-workflow-") as directory:
  temp=Path(directory);build_independent_collection_workflow(SOURCE,ROOT,temp/"a");build_independent_collection_workflow(SOURCE,ROOT,temp/"b");files=sorted(path.relative_to(temp/"a") for path in (temp/"a").rglob("*") if path.is_file());deterministic=all((temp/"a"/name).read_bytes()==(temp/"b"/name).read_bytes()==(PACKAGE/name).read_bytes() for name in files);relocated=temp/"relocated/deep/workflow";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);relocated_result=inspect_independent_collection_workflow(relocated);controls["relocation_verified"]=relocated_result["manifest"]["workflow_bundle_id"]==current["manifest"]["workflow_bundle_id"]
  damages=(("nested_stage_tamper_refused","stages/gate-4-metrics/metric_report.json"),("embedded_evidence_tamper_refused","evidence/gate-5.json"),("gap_report_tamper_refused","gap_report.json"),("offline_status_tamper_refused","offline_status.json"),("outer_manifest_tamper_refused","artifact_manifest.json"))
  for key,file in damages:
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/Path(file)).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_independent_collection_workflow(damaged))
 gap=current["gap_report"];status=current["status"];stages=current["stages"];all_bytes=[path.read_bytes() for path in PACKAGE.rglob("*") if path.is_file()];checks={"all_eight_stage_packages_embedded":len(stages)==current["manifest"]["stage_count"]==8,"all_eight_evidence_records_embedded":len(list((PACKAGE/"evidence").glob("gate-*.json")))==8,"exact_cross_stage_lineage_verified":all(stages[index]["spec"]["gate"]==index+1 for index in range(8)),"one_file_all_ten_operations_bound":current["workflow"]["operations"]==source["operations"] and len(source["operations"])==10,"exact_six_gap_report":gap["verdict"]=="request_more_evidence" and gap["open_requirement_count"]==len(gap["open_requirements"])==6,"offline_prepared_not_sent":status["status"]=="prepared_not_sent" and not status["network_access_performed"],"no_absolute_source_paths_embedded":all(str(ROOT).encode() not in payload and str(ROOT).replace('\\','/').encode() not in payload for payload in all_bytes),"stage_population_path_identity_attacks_refused":all(controls[name] for name in ("stage_omission_refused","stage_reorder_refused","path_traversal_refused","stage_identity_substitution_refused","evidence_identity_substitution_refused")),"operation_and_authority_attacks_refused":all(controls[name] for name in ("operation_omission_refused","training_authority_refused","network_authority_refused","device_authority_refused")),"nested_stage_and_evidence_tampering_refused":controls["nested_stage_tamper_refused"] and controls["embedded_evidence_tamper_refused"],"report_status_manifest_tampering_refused":controls["gap_report_tamper_refused"] and controls["offline_status_tamper_refused"] and controls["outer_manifest_tamper_refused"],"byte_deterministic_bundle":deterministic,"deep_relocation_verified":controls["relocation_verified"],"no_source_edits_training_network_device_dispatch":not status["source_edits_performed"] and not status["training_executed"] and not status["network_access_performed"] and not status["device_access_performed"] and not status["hardware_dispatch_performed"],"no_external_evaluation_hardware_deployment_actuation_authority":not gap["actual_external_evaluation_performed"] and not gap["actual_hardware_measurements_performed"] and not gap["deployment_approved"] and not gap["actuation_authorized"] and not gap["physical_execution_authorized"],"bundle_identity_and_gap_receipt_bound":len(current["manifest"]["workflow_bundle_id"])==len(current["manifest"]["gap_report_id"])==64};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round637.independent-collection-workflow-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"workflow_bundle_id":current["manifest"]["workflow_bundle_id"],"gap_report_id":gap["gap_report_id"],"stage_count":len(stages),"embedded_evidence_count":8,"open_requirement_count":gap["open_requirement_count"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_physical_trials_performed":False,"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"network_access_performed":False,"device_access_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"actuation_authorized":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
