#!/usr/bin/env python3
"""Gate-9 one-file offline revision workflow audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_revision_no_code_workflow import build_revision_workflow,inspect_revision_workflow,validate_config
from src.contracts import ContractValidationError
CONFIG=ROOT/"examples/round639_revision_workflow/workflow.json";PACKAGE=ROOT/"packages/round-639-revision-no-code-workflow"
def refused(fn:Callable[[],Any])->bool:
    try:fn()
    except (ContractValidationError,ValueError,KeyError,TypeError,RuntimeError):return True
    return False
def input_hashes(config:Mapping[str,Any])->dict[str,str]:return {key:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for key,path in config["inputs"].items()}
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();current=inspect_revision_workflow(PACKAGE);summary=current["summary"];handoff=current["handoff"];config=json.loads(CONFIG.read_text());before=input_hashes(config);controls={};mutations={}
    value=copy.deepcopy(config);value["inputs"].pop("round638_uncertainty");mutations["input_omission_refused"]=value
    value=copy.deepcopy(config);value["inputs"]["objective"]="../outside.json";mutations["path_traversal_refused"]=value
    value=copy.deepcopy(config);value["operations"].pop();mutations["operation_omission_refused"]=value
    value=copy.deepcopy(config);value["operations"].reverse();mutations["operation_reorder_refused"]=value
    value=copy.deepcopy(config);value["gate_evidence_identities"]["gate_8"]="0"*64;mutations["evidence_substitution_refused"]=value
    value=copy.deepcopy(config);value["execution"]["training"]=True;mutations["training_execution_refused"]=value
    value=copy.deepcopy(config);value["execution"]["optimizer_steps"]=True;mutations["optimizer_execution_refused"]=value
    value=copy.deepcopy(config);value["execution"]["network"]=True;mutations["network_execution_refused"]=value
    value=copy.deepcopy(config);value["authority"]["deployment_approved"]=True;mutations["deployment_authority_refused"]=value
    for name,value in mutations.items():controls[name]=refused(lambda value=value:validate_config(value,ROOT))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round639-workflow-") as directory:
        temp=Path(directory);first=temp/"first";second=temp/"second";build_revision_workflow(CONFIG,ROOT,first);build_revision_workflow(CONFIG,ROOT,second);names=sorted(x.relative_to(first) for x in first.rglob("*") if x.is_file());deterministic=all((first/n).read_bytes()==(second/n).read_bytes()==(PACKAGE/n).read_bytes() for n in names)
        for key,file in (("embedded_input_tamper_refused","inputs/objective.json"),("nested_stage_tamper_refused","stages/gate-5/proper_uncertainty_audit.json"),("embedded_evidence_tamper_refused","evidence/round-639-revision-backend-adapter-evidence.json"),("handoff_tamper_refused","handoff.json"),("summary_tamper_refused","summary.json"),("manifest_tamper_refused","artifact_manifest.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_revision_workflow(damaged))
        relocated=temp/"deep/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(PACKAGE,relocated);controls["relocation_verified"]=inspect_revision_workflow(relocated)["summary"]==summary
    after=input_hashes(config);checks={"one_file_all_nine_operations_bound":current["workflow"]["operations"]==config["operations"] and summary["operation_count"]==9,"all_nine_inputs_embedded":summary["embedded_input_count"]==9,"all_eight_stages_and_evidence_embedded":summary["stage_count"]==8 and summary["embedded_evidence_count"]==8,"exact_backend_adapter_reproduced":handoff["revision_backend_adapter_id"]==summary["revision_backend_adapter_id"] and len(handoff["revision_backend_adapter_id"])==64,"complete_external_training_handoff":handoff["status"]=="ready_for_user_backend_implementation" and len(handoff["required_callbacks"])==5 and len(handoff["next_user_actions"])==4,"source_inputs_byte_unchanged":before==after and not summary["source_edits_performed"] and not summary["mathematical_edits_performed"],"input_and_path_attacks_refused":controls["input_omission_refused"] and controls["path_traversal_refused"],"operation_attacks_refused":controls["operation_omission_refused"] and controls["operation_reorder_refused"],"evidence_substitution_refused":controls["evidence_substitution_refused"],"execution_and_authority_attacks_refused":all(controls[k] for k in ("training_execution_refused","optimizer_execution_refused","network_execution_refused","deployment_authority_refused")),"embedded_input_and_stage_tampering_refused":controls["embedded_input_tamper_refused"] and controls["nested_stage_tamper_refused"],"embedded_evidence_and_handoff_tampering_refused":controls["embedded_evidence_tamper_refused"] and controls["handoff_tamper_refused"],"outer_summary_and_manifest_tampering_refused":controls["summary_tamper_refused"] and controls["manifest_tamper_refused"],"byte_deterministic_bundle":deterministic,"deep_relocation_verified":controls["relocation_verified"],"offline_zero_training_optimizer_checkpoint_network_device_or_authority":summary["status"]=="prepared_for_external_user_training" and not summary["training_performed"] and summary["optimizer_steps"]==summary["checkpoint_writes"]==0 and not any(summary[k] for k in ("network_access_performed","device_access_performed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"))};checks={k:bool(v) for k,v in checks.items()}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round639.revision-no-code-workflow-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"workflow_bundle_id":summary["workflow_bundle_id"],"handoff_id":handoff["handoff_id"],"revision_backend_adapter_id":handoff["revision_backend_adapter_id"],"stage_count":8,"operation_count":9,"embedded_input_count":9,"embedded_evidence_count":8,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    else:print(text,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
