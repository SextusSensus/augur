#!/usr/bin/env python3
"""Gate 6: frozen role isolation and single-use blind test lifecycle."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.platform_owned_evaluation_lifecycle import EVENTS,advance,build_lifecycle,compile_lifecycle,inspect_lifecycle,load
SOURCE=ROOT/"examples/round640_evaluation_lifecycle/lifecycle.json";ENGINE=ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json";CHECKPOINT=ROOT/"packages/round-640-platform-owned-initial-checkpoint/checkpoint.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw,engine,checkpoint=load(SOURCE),load(ENGINE),load(CHECKPOINT);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate6-") as directory:
        temp=Path(directory);first=build_lifecycle(SOURCE,ENGINE,CHECKPOINT,temp/"first");second=build_lifecycle(SOURCE,ENGINE,CHECKPOINT,temp/"second");lifecycle=first["lifecycle"]
        checks["nominal_lifecycle"]=lifecycle["schema"]=="worldmodel.compiled-platform-owned-evaluation-lifecycle.v1" and lifecycle["role_pair_count"]==6
        checks["deterministic_identity"]=lifecycle==second["lifecycle"]
        relocated=temp/"deep/nested/lifecycle";relocated.parent.mkdir(parents=True);shutil.copytree(temp/"first",relocated);checks["deep_relocation"]=inspect_lifecycle(relocated,SOURCE,ENGINE,CHECKPOINT)["lifecycle"]==lifecycle
        state=lifecycle["initial_runtime_state"]
        for index,event in enumerate(EVENTS):state=advance(state,event,hashlib.sha256(f"payload:{index}".encode()).hexdigest())
        checks["valid_ordered_chain"]=state["state"]=="test_consumed" and state["next_event_index"]==8 and len(state["event_receipts"])==8
        checks["receipt_chain_unique"]=len(set(state["event_receipts"]))==8 and all(len(value)==64 for value in state["event_receipts"])
        checks["commitment_before_open"]=state["test_prediction_commitment"]==hashlib.sha256(b"payload:5").hexdigest() and state["test_targets_opened"] and state["test_consumed"]
        checks["terminal_test_reuse_rejected"]=rejects(lambda:advance(state,"consume_test_once","0"*64))
        checks["out_of_order_rejected"]=rejects(lambda:advance(lifecycle["initial_runtime_state"],"open_test_targets","0"*64))
        checks["malformed_receipt_rejected"]=rejects(lambda:advance(lifecycle["initial_runtime_state"],"start_training","bad"))
        changed=copy.deepcopy(lifecycle["initial_runtime_state"]);changed["next_event_index"]=99;checks["invalid_state_index_rejected"]=rejects(lambda:advance(changed,"start_training","0"*64))
        changed=copy.deepcopy(engine);changed["engine_report_id"]="0"*64;checks["engine_substitution_rejected"]=rejects(lambda:compile_lifecycle(raw,changed,checkpoint))
        changed=copy.deepcopy(checkpoint);changed["checkpoint_id"]="0"*64;checks["checkpoint_substitution_rejected"]=rejects(lambda:compile_lifecycle(raw,engine,changed))
        changed=copy.deepcopy(raw);changed["roles"]["test"]="reusable";checks["role_weakening_rejected"]=rejects(lambda:compile_lifecycle(changed,engine,checkpoint))
        changed=copy.deepcopy(raw);changed["disjointness"]["whole_causal_groups_required"]=False;checks["disjointness_weakening_rejected"]=rejects(lambda:compile_lifecycle(changed,engine,checkpoint))
        changed=copy.deepcopy(raw);changed["authority"]["test_targets_present"]=True;checks["target_authority_rejected"]=rejects(lambda:compile_lifecycle(changed,engine,checkpoint))
        (temp/"first/evaluation_lifecycle.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_lifecycle(temp/"first",SOURCE,ENGINE,CHECKPOINT))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 6 differs: {checks}")
    result={"schema":"worldmodel.round640.platform-owned-evaluation-lifecycle-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"compiled_lifecycle_id":lifecycle["compiled_lifecycle_id"],"role_count":4,"role_pair_count":6,"disjointness_key_count":5,"ordered_event_count":8,"valid_probe_terminal_state":state["state"],"test_open_count":0,"test_consume_count":0,"external_evaluation_performed":False,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
