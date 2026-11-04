#!/usr/bin/env python3
"""Gate 5: atomic initialized checkpoint and exact zero-step resume."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.platform_owned_initial_checkpoint import ZERO,build_initial_checkpoint,inspect_checkpoint,load,resume_checkpoint,validate_checkpoint
SOURCE=ROOT/"examples/round640_checkpoint/checkpoint.json";ARCH=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json";TENSORS=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json";FORWARD=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json";ENGINE=ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw,arch,tensors,forward,engine=load(SOURCE),load(ARCH),load(TENSORS),load(FORWARD),load(ENGINE);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate5-") as directory:
        package=Path(directory)/"checkpoint";checkpoint=build_initial_checkpoint(SOURCE,ARCH,TENSORS,FORWARD,ENGINE,package);metadata=load(package/"checkpoint.json")
        checks["nominal_atomic_checkpoint"]=checkpoint["atomic_commit"] and checkpoint["checkpoint_sequence"]==0 and checkpoint["parent_checkpoint_id"]==ZERO
        checks["nonexecutable_payload_inventory"]={p.name for p in package.iterdir()}=={"model.safetensors","optimizer.json","scheduler.json","sampler.json","rng.json","checkpoint.json","artifact_manifest.json"} and not any(p.suffix in {".pt",".pth",".pkl",".pickle"} for p in package.iterdir())
        resumed=resume_checkpoint(package,SOURCE,ARCH,TENSORS,FORWARD,ENGINE,checkpoint["checkpoint_id"],0,ZERO);checks["exact_resume"]=resumed["resume_verified"] and resumed["parameter_digest"]==forward["parameter_digest"]
        checks["optimizer_state_zero"]=load(package/"optimizer.json")["state"]=={} and load(package/"optimizer.json")["step"]==0
        checks["scheduler_state_zero"]=load(package/"scheduler.json")["step"]==0 and load(package/"scheduler.json")["total_steps"] is None
        checks["sampler_cursor_zero"]=load(package/"sampler.json")["epoch"]==0 and load(package/"sampler.json")["next_microbatch"]==0 and load(package/"sampler.json")["rows_consumed"]==0
        rng=load(package/"rng.json");checks["rng_lineage_complete"]=rng["job_seed"]==640003 and len(rng["member_seeds"])==5 and len(set(rng["member_seeds"]))==5
        checks["zero_training_state"]=metadata["state"]=={"optimizer_step":0,"scheduler_step":0,"epoch":0,"next_microbatch":0,"rows_consumed":0,"backward_calls":0} and all(metadata["authority"][key] in (False,0) for key in ["training_executed","optimizer_steps","checkpoint_training_writes","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        checks["rollback_rejected"]=rejects(lambda:resume_checkpoint(package,SOURCE,ARCH,TENSORS,FORWARD,ENGINE,checkpoint["checkpoint_id"],1,ZERO))
        checks["parent_substitution_rejected"]=rejects(lambda:resume_checkpoint(package,SOURCE,ARCH,TENSORS,FORWARD,ENGINE,checkpoint["checkpoint_id"],0,"1"*64))
        checks["checkpoint_substitution_rejected"]=rejects(lambda:resume_checkpoint(package,SOURCE,ARCH,TENSORS,FORWARD,ENGINE,"1"*64,0,ZERO))
        changed=copy.deepcopy(engine);changed["engine_report_id"]="0"*64;checks["engine_lineage_rejected"]=rejects(lambda:validate_checkpoint(raw,arch,tensors,forward,changed))
        changed=copy.deepcopy(tensors);changed["canonical_tensor_bundle_id"]="0"*64;checks["tensor_lineage_rejected"]=rejects(lambda:validate_checkpoint(raw,arch,changed,forward,engine))
        changed=copy.deepcopy(raw);changed["serialization"]["model"]="pickle";checks["executable_serialization_rejected"]=rejects(lambda:validate_checkpoint(changed,arch,tensors,forward,engine))
        changed=copy.deepcopy(raw);changed["authority"]["optimizer_steps_permitted"]=True;checks["step_authority_rejected"]=rejects(lambda:validate_checkpoint(changed,arch,tensors,forward,engine))
        model_bytes=(package/"model.safetensors").read_bytes();(package/"model.safetensors").write_bytes(model_bytes[:-1]+bytes([model_bytes[-1]^1]));checks["payload_tamper_rejected"]=rejects(lambda:inspect_checkpoint(package,SOURCE,ARCH,TENSORS,FORWARD,ENGINE))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 5 differs: {checks}")
    result={"schema":"worldmodel.round640.platform-owned-initial-checkpoint-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"checkpoint_id":checkpoint["checkpoint_id"],"parameter_digest":checkpoint["parameter_digest"],"checkpoint_sequence":0,"resume_exact":True,"atomic_commit":True,"payload_count":6,"optimizer_steps":0,"backward_calls":0,"rows_consumed_for_training":0,"checkpoint_training_writes":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
