#!/usr/bin/env python3
"""Gate 8: one declarative no-code job and honest external-data preflight."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.platform_owned_single_command_job import build_job,compile_job,inspect_job,load
SOURCE=ROOT/"examples/round640_single_command_job/job.json";PATHS={"architecture":ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json","tensors":ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json","engine":ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json","checkpoint":ROOT/"packages/round-640-platform-owned-initial-checkpoint/checkpoint.json","lifecycle":ROOT/"packages/round-640-platform-owned-evaluation-lifecycle/evaluation_lifecycle.json","compute":ROOT/"packages/round-640-platform-owned-compute-portability/compute_report.json"}
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw=load(SOURCE);components={name:load(path) for name,path in PATHS.items()};hashes={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in PATHS.items()};checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate8-") as directory:
        temp=Path(directory);first=build_job(SOURCE,PATHS,temp/"first");second=build_job(SOURCE,PATHS,temp/"second");job=first["job"]
        checks["nominal_job_compilation"]=job["schema"]=="worldmodel.compiled-platform-owned-single-command-training-job.v1"
        checks["deterministic_identity"]=job==second["job"]
        relocated=temp/"deep/nested/job";relocated.parent.mkdir(parents=True);shutil.copytree(temp/"first",relocated);checks["deep_relocation"]=inspect_job(relocated,SOURCE,PATHS)["job"]==job
        checks["seven_platform_owned_stages"]=len(job["resolved_stages"])==7 and all(stage["owner"]=="platform" and stage["index"]==index for index,stage in enumerate(job["resolved_stages"]))
        checks["single_entrypoint"]=job["execution"]["entrypoint"]=="run_platform_owned_training_job.py --job job.json" and (temp/"first/RUN.txt").read_text().count("\n")==1
        checks["honest_external_data_preflight"]=job["preflight"]["status"]=="blocked_missing_external_dataset" and job["preflight"]["blocking_field"]=="user_inputs.dataset_uri"
        checks["zero_user_code"]=job["user_code_files_required"]==0 and job["user_callbacks_required"]==0 and not job["preflight"]["code_changes_required"]
        checks["all_component_hashes_bound"]=job["component_sha256"]==hashes and len(hashes)==6
        checks["no_execution"]=all(job[key] in (False,0) for key in ["training_calls","optimizer_steps","checkpoint_writes","external_evaluation_performed","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        changed=copy.deepcopy(components);changed["architecture"]["builtin_architecture_id"]="0"*64;checks["architecture_substitution_rejected"]=rejects(lambda:compile_job(raw,changed,hashes))
        changed=copy.deepcopy(components);changed["compute"]["compute_report_id"]="0"*64;checks["compute_substitution_rejected"]=rejects(lambda:compile_job(raw,changed,hashes))
        changed=copy.deepcopy(raw);changed["stages"][0],changed["stages"][1]=changed["stages"][1],changed["stages"][0];checks["stage_reordering_rejected"]=rejects(lambda:compile_job(changed,components,hashes))
        changed=copy.deepcopy(raw);changed["user_inputs"]["output_directory"]="../escape";checks["output_traversal_rejected"]=rejects(lambda:compile_job(changed,components,hashes))
        changed=copy.deepcopy(raw);changed["execution"]["user_callbacks_required"]=1;checks["callback_escalation_rejected"]=rejects(lambda:compile_job(changed,components,hashes))
        changed=copy.deepcopy(raw);changed["authority"]["training_execution_permitted"]=True;checks["training_authority_rejected"]=rejects(lambda:compile_job(changed,components,hashes))
        (temp/"first/compiled_job.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_job(temp/"first",SOURCE,PATHS))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 8 differs: {checks}")
    result={"schema":"worldmodel.round640.platform-owned-single-command-job-evidence.v1","status":"pass","seal_gate":8,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"compiled_job_id":job["compiled_job_id"],"stage_count":7,"component_count":6,"preflight_status":job["preflight"]["status"],"user_code_files_required":0,"user_callbacks_required":0,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
