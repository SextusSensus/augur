#!/usr/bin/env python3
"""Gate-9 one-file offline workflow, nested receipt, gap, and relocation audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_counterfactual_long_horizon_workflow import build_no_code_workflow,inspect_no_code_workflow,validate_config
from src.contracts import ContractValidationError
CONFIG=ROOT/"examples/round638_no_code_workflow/workflow.json";PACKAGE=ROOT/"packages/round-638-no-code-workflow"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError):return True
    return False
def input_hashes(config:dict[str,Any])->dict[str,str]:return {key:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for key,path in config["inputs"].items()}
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect_no_code_workflow(PACKAGE);summary=current["summary"];gap=current["gap_report"];config=json.loads(CONFIG.read_text());before=input_hashes(config);controls={};mutations={}
    value=copy.deepcopy(config);value["inputs"].pop("physics_context");mutations["input_omission_refused"]=value
    value=copy.deepcopy(config);value["inputs"]["physics_context"]="../outside.json";mutations["path_traversal_refused"]=value
    value=copy.deepcopy(config);value["operations"].pop();mutations["operation_omission_refused"]=value
    value=copy.deepcopy(config);value["operations"].reverse();mutations["operation_reorder_refused"]=value
    value=copy.deepcopy(config);value["gate_evidence_identities"]["gate_8"]="0"*64;mutations["evidence_identity_substitution_refused"]=value
    value=copy.deepcopy(config);value["execution"]["training"]=True;mutations["training_execution_refused"]=value
    value=copy.deepcopy(config);value["execution"]["network"]=True;mutations["network_execution_refused"]=value
    value=copy.deepcopy(config);value["authority"]["deployment_approved"]=True;mutations["deployment_authority_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_config(value,ROOT))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round638-workflow-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_no_code_workflow(CONFIG,ROOT,first);build_no_code_workflow(CONFIG,ROOT,second);names=sorted(f.relative_to(first) for f in first.rglob("*") if f.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        for key,file in (("embedded_input_tamper_refused","inputs/physics_context.json"),("nested_stage_tamper_refused","stages/gate-5-long-horizon/long_horizon_report.json"),("embedded_evidence_tamper_refused","evidence/round-638-long-horizon-metrics-evidence.json"),("gap_report_tamper_refused","gap_report.json"),("summary_tamper_refused","summary.json"),("outer_manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_no_code_workflow(damaged))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect_no_code_workflow(relocated)["summary"]==summary
    after=input_hashes(config);checks={"one_file_all_nine_operations_bound":current["workflow"]["operations"]==config["operations"] and summary["operation_count"]==9,"all_ten_inputs_embedded":summary["embedded_input_count"]==10,"all_eight_stages_and_evidence_embedded":summary["stage_count"]==8 and summary["embedded_evidence_count"]==8,"exact_revision_verdict_reproduced":gap["verdict"]=="request_model_revision" and current["verdict"]["verdict"]==gap["verdict"],"exact_six_gap_report":gap["open_requirement_count"]==6 and gap["open_requirements"]==current["verdict"]["open_requirements"],"source_inputs_byte_unchanged":before==after and not summary["source_edits_performed"] and not summary["mathematical_edits_performed"],"input_and_path_attacks_refused":controls["input_omission_refused"] and controls["path_traversal_refused"],"operation_attacks_refused":controls["operation_omission_refused"] and controls["operation_reorder_refused"],"evidence_identity_substitution_refused":controls["evidence_identity_substitution_refused"],"execution_and_authority_attacks_refused":all(controls[k] for k in ("training_execution_refused","network_execution_refused","deployment_authority_refused")),"embedded_input_and_stage_tampering_refused":controls["embedded_input_tamper_refused"] and controls["nested_stage_tamper_refused"],"embedded_evidence_and_gap_tampering_refused":controls["embedded_evidence_tamper_refused"] and controls["gap_report_tamper_refused"],"outer_summary_and_manifest_tampering_refused":controls["summary_tamper_refused"] and controls["outer_manifest_tamper_refused"],"byte_deterministic_bundle":deterministic,"deep_relocation_verified":controls["relocation_verified"],"offline_no_training_network_device_dispatch_or_authority":summary["status"]=="prepared_offline" and not any(summary[k] for k in ("training_performed","network_access_performed","device_access_performed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round638.no-code-workflow-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"workflow_bundle_id":summary["workflow_bundle_id"],"gap_report_id":gap["gap_report_id"],"stage_count":8,"operation_count":9,"embedded_input_count":10,"embedded_evidence_count":8,"verdict":gap["verdict"],"open_requirement_count":gap["open_requirement_count"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
