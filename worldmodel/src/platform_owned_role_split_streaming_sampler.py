"""Deterministic lifecycle partitions and resumable causal-group sampler."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any, Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

ROLES=("train","validation","calibration","test")

def reject(condition:bool,message:str)->None:
    if condition: raise ContractValidationError(message)

def _digest(value:Any)->str:return hashlib.sha256(canonical(value)).hexdigest()
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("sampler input is unreadable") from exc
    reject(not isinstance(value,dict),"sampler input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def compile_split_and_sampler(intake:Mapping[str,Any],authorization:Mapping[str,Any])->dict[str,Any]:
    reject(intake.get("schema")!="worldmodel.platform-owned-external-dataset-intake.v1" or authorization.get("schema")!="worldmodel.platform-owned-training-execution-authorization.v1","sampler upstream schema differs")
    reject(intake.get("authorization_id")!=authorization.get("authorization_id") or intake.get("dataset_sha256")!=authorization.get("dataset_sha256"),"sampler lineage differs")
    reject(authorization.get("status")!="authorized_for_bounded_external_execution","sampler authorization differs")
    groups=intake.get("public_groups");reject(not isinstance(groups,list) or not groups,"sampler groups differ")
    partitions={role:[] for role in ROLES}
    for group in groups:
        role=group.get("lifecycle_role");reject(role not in ROLES,"sampler role differs")
        branches=group.get("branches");reject(not isinstance(branches,list) or len(branches)!=2,"sampler causal pair differs")
        if role=="test":reject(any("targets" in branch or "target_valid" in branch for branch in branches),"sampler test target exposure")
        partitions[role].append(group["causal_group_id"])
    for role in ROLES:partitions[role]=sorted(partitions[role])
    reject(any(not partitions[role] for role in ROLES),"sampler role coverage differs")
    train=set(partitions["train"]);reject(any(train & set(partitions[role]) for role in ROLES[1:]),"sampler train leakage")
    seed=authorization.get("job_seed");reject(not isinstance(seed,int) or isinstance(seed,bool) or seed<0,"sampler seed differs")
    microbatch=int(authorization.get("microbatch_size",0));accumulation=int(authorization.get("gradient_accumulation_steps",0));reject(microbatch<1 or accumulation<1,"sampler batch policy differs")
    record={"schema":"worldmodel.platform-owned-role-split-streaming-sampler.v1","intake_id":intake["intake_id"],"authorization_id":authorization["authorization_id"],"dataset_sha256":intake["dataset_sha256"],"partitions":partitions,"sampling_unit":"whole-causal-group-with-two-branches","shuffle":"sha256-seeded-epoch-permutation","seed":seed,"microbatch_group_capacity":microbatch,"gradient_accumulation_steps":accumulation,"train_group_count":len(partitions["train"]),"train_branch_count":2*len(partitions["train"]),"validation_or_calibration_or_test_draws":0,"user_sampler_code_required":False,"optimizer_steps":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};record["sampler_plan_id"]=_digest(record);return record

def epoch_order(plan:Mapping[str,Any],epoch:int)->list[str]:
    reject(plan.get("schema")!="worldmodel.platform-owned-role-split-streaming-sampler.v1" or not isinstance(epoch,int) or isinstance(epoch,bool) or epoch<0,"sampler epoch differs")
    return sorted(plan["partitions"]["train"],key=lambda item:hashlib.sha256(f'{plan["seed"]}:{epoch}:{item}'.encode()).digest())

def initial_state(plan:Mapping[str,Any])->dict[str,Any]:
    order=epoch_order(plan,0);state={"schema":"worldmodel.platform-owned-streaming-sampler-state.v1","sampler_plan_id":plan["sampler_plan_id"],"epoch":0,"cursor":0,"draw_count":0,"epoch_order_sha256":_digest(order),"last_group_id":None};state["state_id"]=_digest(state);return state

def advance(plan:Mapping[str,Any],state:Mapping[str,Any],count:int)->tuple[list[str],dict[str,Any]]:
    reject(not isinstance(count,int) or isinstance(count,bool) or count<1,"sampler draw count differs")
    expected_id=_digest({k:v for k,v in state.items() if k!="state_id"});reject(state.get("state_id")!=expected_id or state.get("sampler_plan_id")!=plan.get("sampler_plan_id"),"sampler state differs")
    epoch,cursor=int(state["epoch"]),int(state["cursor"]);draws=[]
    for _ in range(count):
        order=epoch_order(plan,epoch)
        if cursor>=len(order):epoch+=1;cursor=0;order=epoch_order(plan,epoch)
        draws.append(order[cursor]);cursor+=1
    next_order=epoch_order(plan,epoch);next_state={"schema":"worldmodel.platform-owned-streaming-sampler-state.v1","sampler_plan_id":plan["sampler_plan_id"],"epoch":epoch,"cursor":cursor,"draw_count":int(state["draw_count"])+count,"epoch_order_sha256":_digest(next_order),"last_group_id":draws[-1]};next_state["state_id"]=_digest(next_state);return draws,next_state

def build_sampler(intake_path:Path,authorization_path:Path,output:Path)->dict[str,Any]:
    plan=compile_split_and_sampler(load(intake_path),load(authorization_path));state=initial_state(plan);output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"sampler_plan.json").write_bytes(canonical(plan));(temp/"sampler_state.json").write_bytes(canonical(state));files={p.name:sha(p) for p in temp.iterdir()};manifest={"schema":"worldmodel.platform-owned-role-split-streaming-sampler-package.v1","sampler_plan_id":plan["sampler_plan_id"],"files":files};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_sampler(output,intake_path,authorization_path)

def inspect_sampler(package:Path,intake_path:Path,authorization_path:Path)->dict[str,Any]:
    manifest,plan,state=load(package/"artifact_manifest.json"),load(package/"sampler_plan.json"),load(package/"sampler_state.json");files={p.name:sha(p) for p in package.iterdir() if p.name!="artifact_manifest.json"};expected=compile_split_and_sampler(load(intake_path),load(authorization_path));expected_state=initial_state(expected);reject(manifest!={"schema":"worldmodel.platform-owned-role-split-streaming-sampler-package.v1","sampler_plan_id":plan.get("sampler_plan_id"),"files":files} or set(files)!={"sampler_plan.json","sampler_state.json"},"sampler package differs");reject(plan!=expected or state!=expected_state,"sampler package identity differs");return {"package":manifest,"plan":plan,"state":state}

__all__=["ROLES","advance","build_sampler","compile_split_and_sampler","epoch_order","initial_state","inspect_sampler"]
