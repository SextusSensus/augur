#!/usr/bin/env python3
"""Gate 2: canonical no-code trajectory tensorization."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.canonical_revision_trajectory_tensorizer import build_tensors,compile_tensors,inspect_tensors,load
from src.contracts import ContractValidationError
SOURCE=ROOT/"examples/round640_canonical_tensorizer/tensorizer.json";ARCH=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json";BATCH=ROOT/"packages/round-639-revision-trajectory-batch/revision_batch.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(value:dict[str,Any])->str:return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();raw,architecture,batch=load(SOURCE),load(ARCH),load(BATCH);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate2-") as directory:
        temp=Path(directory);first=build_tensors(SOURCE,ARCH,BATCH,temp/"first");second=build_tensors(SOURCE,ARCH,BATCH,temp/"second");t=first["tensors"]
        checks["nominal_tensorization"]=t["schema"]=="worldmodel.canonical-revision-trajectory-tensors.v1"
        checks["deterministic_identity"]=t==second["tensors"]
        relocated=temp/"deep/nested/relocated";relocated.parent.mkdir(parents=True);shutil.copytree(temp/"first",relocated);checks["deep_relocation"]=inspect_tensors(relocated,SOURCE,ARCH,BATCH)["tensors"]==t
        checks["exact_shapes"]=t["shapes"]=={"history_state":[2,2,4],"history_event":[2,2,2],"actions":[2,2,8,3],"target_state":[2,2,3,4],"target_event":[2,2,3,2],"causal_pairs":[2,2,2]}
        checks["exact_body_indexing"]=t["body_vocabulary"]==["reference-arm-v1","reference-mobile-v1"] and t["body_indices"]==[0,1]
        checks["causal_pairs_preserved"]=t["causal_pairs"]==[[[0,0],[0,1]],[[1,0],[1,1]]] and t["branch_ids"]==[["push-positive","push-negative"],["steer-left","steer-right"]]
        checks["state_event_separation"]=t["history_state"][0][1]==[0.01,0.0,0.1,0.0] and t["history_event"][0][1]==[1.0,0.0] and t["target_event"][1][0][0]==[0.0,0.0]
        checks["masks_and_no_execution"]=all(all(row) for row in t["history_mask"]) and all(all(all(row) for row in group) for group in t["action_mask"]) and all(t[k] in (False,0) for k in ["training_calls","optimizer_steps","checkpoint_writes","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        changed=copy.deepcopy(architecture);changed["builtin_architecture_id"]="0"*64;checks["architecture_substitution_rejected"]=rejects(lambda:compile_tensors(raw,changed,batch))
        changed=copy.deepcopy(batch);changed["revision_batch_id"]="0"*64;checks["batch_substitution_rejected"]=rejects(lambda:compile_tensors(raw,architecture,changed))
        changed=copy.deepcopy(raw);changed["semantics"]["action_width"]=4;checks["semantic_change_rejected"]=rejects(lambda:compile_tensors(changed,architecture,batch))
        changed=copy.deepcopy(batch);changed["causal_groups"][0]["history"][0][0]=float("nan");checks["nonfinite_rejected"]=rejects(lambda:compile_tensors(raw,architecture,changed))
        changed=copy.deepcopy(batch);changed["causal_groups"][0]["branches"].pop();checks["incomplete_causal_pair_rejected"]=rejects(lambda:compile_tensors(raw,architecture,changed))
        changed=copy.deepcopy(batch);changed["causal_groups"][0]["branches"][0]["action_valid"].pop();checks["mask_mismatch_rejected"]=rejects(lambda:compile_tensors(raw,architecture,changed))
        changed=copy.deepcopy(raw);changed["authority"]["user_loader_code_required"]=True;checks["user_code_escalation_rejected"]=rejects(lambda:compile_tensors(changed,architecture,batch))
        (temp/"first/canonical_tensors.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_tensors(temp/"first",SOURCE,ARCH,BATCH))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 2 differs: {checks}")
    result={"schema":"worldmodel.round640.canonical-trajectory-tensorizer-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"canonical_tensor_bundle_id":t["canonical_tensor_bundle_id"],"shapes":t["shapes"],"body_count":len(t["body_vocabulary"]),"causal_pair_count":len(t["causal_pairs"]),"user_loader_code_required":False,"user_callback_count":0,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
