"""Typed recurrent factual/counterfactual batch boundary for model revision."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .body_conditioned_failure_directed_revision_objective import inspect_revision_objective
from .contracts import ContractValidationError

FIELDS={"schema","revision_objective_id","dataset_id","lifecycle_role","units","horizon_steps","step_seconds","state_components","action_width","causal_groups","authority"}
GROUP_FIELDS={"causal_group_id","embodiment_id","regime","history","history_valid","branches"}
BRANCH_FIELDS={"branch_id","intervention","actions","action_valid","targets","target_valid"}
UNITS={"position":"m","orientation":"rad","linear_velocity":"m/s","angular_velocity":"rad/s","action":"normalized_command","time":"s"}
COMPONENTS=["position","orientation","linear_velocity","angular_velocity","contact_state","constraint_state"]
AUTHORITY={"development_fixture_only":True,"round638_evaluation_data_permitted":False,"training_executed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
FORBIDDEN_ROLES={"calibration","test","evaluation","heldout_test"}

def reject(condition:bool,message:str)->None:
    if condition: raise ContractValidationError(message)

def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("revision batch JSON is unreadable") from exc
    reject(not isinstance(value,dict),"revision batch root differs");return value

def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def finite_vector(value:Any,width:int)->bool:
    return isinstance(value,list) and len(value)==width and all(not isinstance(x,bool) and isinstance(x,(int,float)) and math.isfinite(float(x)) for x in value)

def validate_batch(raw:Mapping[str,Any],objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.failure-directed-revision-batch.v1","revision batch fields differ")
    objective=inspect_revision_objective(objective_package,objective_source,evidence_paths)["objective"]
    reject(raw.get("revision_objective_id")!=objective["revision_objective_id"],"revision batch objective lineage differs")
    reject(raw.get("dataset_id")!="round639-development-training-fixture-v1" or raw.get("lifecycle_role")!="development_training_fixture" or raw.get("lifecycle_role") in FORBIDDEN_ROLES,"revision batch lifecycle differs")
    reject(raw.get("units")!=UNITS or raw.get("horizon_steps")!=[1,4,8] or raw.get("state_components")!=COMPONENTS or raw.get("action_width")!=3,"revision batch tensor semantics differ")
    step=raw.get("step_seconds");reject(isinstance(step,bool) or not isinstance(step,(int,float)) or not math.isfinite(float(step)) or float(step)<=0,"revision batch timing differs")
    groups=raw.get("causal_groups");reject(not isinstance(groups,list) or len(groups)<2,"revision batch group population differs")
    group_ids=set();embodiments=set();regimes=set();branch_count=0
    for group in groups:
        reject(not isinstance(group,Mapping) or set(group)!=GROUP_FIELDS,"revision batch group fields differ")
        gid=group.get("causal_group_id");reject(not isinstance(gid,str) or not gid or gid in group_ids or "round638" in gid.lower(),"revision batch group identity differs");group_ids.add(gid)
        embodiment=group.get("embodiment_id");regime=group.get("regime");reject(embodiment not in {"reference-arm-v1","reference-mobile-v1"} or regime not in {"contact","free_motion","obstacle"},"revision batch subgroup differs");embodiments.add(embodiment);regimes.add(regime)
        history=group.get("history");valid=group.get("history_valid");reject(not isinstance(history,list) or len(history)<2 or not all(finite_vector(row,6) for row in history) or not isinstance(valid,list) or len(valid)!=len(history) or not all(isinstance(x,bool) for x in valid) or not any(valid),"revision batch history differs")
        branches=group.get("branches");reject(not isinstance(branches,list) or len(branches)!=2,"revision batch causal pair differs")
        branch_ids=set();interventions=set()
        for branch in branches:
            reject(not isinstance(branch,Mapping) or set(branch)!=BRANCH_FIELDS,"revision batch branch fields differ")
            bid=branch.get("branch_id");intervention=branch.get("intervention");reject(not isinstance(bid,str) or not bid or bid in branch_ids or not isinstance(intervention,str) or not intervention.startswith("do(") or intervention in interventions,"revision batch intervention differs");branch_ids.add(bid);interventions.add(intervention)
            actions=branch.get("actions");action_valid=branch.get("action_valid");targets=branch.get("targets");target_valid=branch.get("target_valid")
            reject(not isinstance(actions,list) or len(actions)!=8 or not all(finite_vector(row,3) for row in actions) or not isinstance(action_valid,list) or len(action_valid)!=8 or not all(isinstance(x,bool) for x in action_valid) or not all(action_valid),"revision batch action sequence differs")
            reject(not isinstance(targets,list) or len(targets)!=3 or not all(finite_vector(row,6) for row in targets) or not isinstance(target_valid,list) or len(target_valid)!=3 or not all(isinstance(x,bool) for x in target_valid) or not all(target_valid),"revision batch target sequence differs")
            reject(any(row[4] not in (0,1) or row[5] not in (0,1) for row in targets),"revision batch event target differs");branch_count+=1
    reject(embodiments!={"reference-arm-v1","reference-mobile-v1"} or not {"contact","obstacle"}.issubset(regimes),"revision batch required subgroup coverage differs")
    reject(raw.get("authority")!=AUTHORITY,"revision batch authority differs")
    return dict(raw)

def scientific_batch(raw:Mapping[str,Any])->dict[str,Any]:
    groups=raw["causal_groups"]
    result={**raw,"causal_group_count":len(groups),"branch_count":sum(len(g["branches"]) for g in groups),"trajectory_target_count":sum(len(b["targets"]) for g in groups for b in g["branches"]),"action_step_count":sum(len(b["actions"]) for g in groups for b in g["branches"]),"round638_case_ids_consumed":0,"evaluation_rows_consumed":0,"optimizer_steps":0,"actual_training_executed":False}
    result["revision_batch_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

def build_revision_batch(source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    batch=scientific_batch(validate_batch(load(source),objective_package,objective_source,evidence_paths))
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"revision_batch.json").write_bytes(canonical(batch));manifest={"schema":"worldmodel.revision-trajectory-batch-package.v1","revision_batch_id":batch["revision_batch_id"],"files":{"revision_batch.json":sha(temp/"revision_batch.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_revision_batch(output,source,objective_package,objective_source,evidence_paths)

def inspect_revision_batch(package:Path,source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest=load(package/"artifact_manifest.json");batch=load(package/"revision_batch.json");reject(manifest.get("schema")!="worldmodel.revision-trajectory-batch-package.v1" or set(manifest.get("files",{}))!={"revision_batch.json"} or sha(package/"revision_batch.json")!=manifest["files"]["revision_batch.json"],"revision batch package differs")
    expected=scientific_batch(validate_batch(load(source),objective_package,objective_source,evidence_paths));reject(batch!=expected or manifest.get("revision_batch_id")!=expected["revision_batch_id"],"revision batch identity differs");return {"package":manifest,"batch":batch}

__all__=["build_revision_batch","inspect_revision_batch","scientific_batch","validate_batch"]
