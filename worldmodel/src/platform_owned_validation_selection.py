"""Validation-only checkpoint selection and preregistered early stopping."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

POLICY={"metric":"seven_term_total_loss","mode":"min","minimum_delta":1e-9,"patience_evaluations":2,"tie_break":"earliest-checkpoint-sequence","training_metric_selection_forbidden":True,"calibration_metric_selection_forbidden":True,"test_metric_selection_forbidden":True}

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("validation selection input is unreadable") from exc
    reject(not isinstance(value,dict),"validation selection input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def compile_selection(candidates:Mapping[str,Any],intake:Mapping[str,Any],authorization:Mapping[str,Any])->dict[str,Any]:
    reject(candidates.get("schema")!="worldmodel.platform-owned-validation-candidates.v1" or set(candidates)!={"schema","authorization_id","intake_id","policy","candidates","authority"},"validation candidates fields differ");reject(candidates.get("authorization_id")!=authorization.get("authorization_id") or candidates.get("intake_id")!=intake.get("intake_id"),"validation selection lineage differs");reject(candidates.get("policy")!=POLICY or candidates.get("authority")!={"contract_probe_only":True,"authentic_external_training_claimed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False},"validation selection policy differs")
    validation_ids=set(intake.get("role_counts",{})) and {group["causal_group_id"] for group in intake.get("public_groups",[]) if group.get("lifecycle_role")=="validation"};reject(not validation_ids,"validation partition is empty");rows=candidates.get("candidates");reject(not isinstance(rows,list) or not rows,"validation candidates differ");previous=-1;best=None;stale=0;trace=[]
    for row in rows:
        reject(not isinstance(row,Mapping) or set(row)!={"checkpoint_id","checkpoint_sequence","optimizer_step","parameter_digest","lifecycle_role","causal_group_ids","metric","value","finite","checkpoint_frozen_for_evaluation"},"validation candidate fields differ");sequence=row["checkpoint_sequence"];reject(not isinstance(sequence,int) or isinstance(sequence,bool) or sequence<=previous or row["optimizer_step"]!=sequence,"validation candidate order differs");previous=sequence;reject(row["lifecycle_role"]!="validation" or set(row["causal_group_ids"])!=validation_ids,"validation candidate role differs");reject(row["metric"]!=POLICY["metric"] or row["finite"] is not True or not isinstance(row["value"],(int,float)) or isinstance(row["value"],bool) or not math.isfinite(float(row["value"])),"validation candidate metric differs");reject(row["checkpoint_frozen_for_evaluation"] is not True,"validation candidate checkpoint mutability differs")
        improved=best is None or float(row["value"])<float(best["value"])-POLICY["minimum_delta"]
        if improved:best=dict(row);stale=0
        else:stale+=1
        trace.append({"checkpoint_sequence":sequence,"value":float(row["value"]),"improved":improved,"stale_evaluations":stale})
    stopped=stale>=POLICY["patience_evaluations"];record={"schema":"worldmodel.platform-owned-validation-selection.v1","authorization_id":authorization["authorization_id"],"intake_id":intake["intake_id"],"policy":POLICY,"candidate_count":len(rows),"selected_checkpoint_id":best["checkpoint_id"],"selected_checkpoint_sequence":best["checkpoint_sequence"],"selected_parameter_digest":best["parameter_digest"],"selected_validation_value":float(best["value"]),"selection_role":"validation","trace":trace,"early_stop_triggered":stopped,"stale_evaluations":stale,"train_metric_reads":0,"calibration_metric_reads":0,"test_metric_reads":0,"blind_test_targets_opened":False,"checkpoint_mutations_during_selection":0,"authentic_external_training_claimed":False,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};record["selection_id"]=hashlib.sha256(canonical(record)).hexdigest();return record

def build_selection(candidates_path:Path,intake_path:Path,authorization_path:Path,output:Path)->dict[str,Any]:
    record=compile_selection(load(candidates_path),load(intake_path),load(authorization_path));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"validation_selection.json";artifact.write_bytes(canonical(record));manifest={"schema":"worldmodel.platform-owned-validation-selection-package.v1","selection_id":record["selection_id"],"files":{"validation_selection.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_selection(output,candidates_path,intake_path,authorization_path)

def inspect_selection(package:Path,candidates_path:Path,intake_path:Path,authorization_path:Path)->dict[str,Any]:
    manifest,record=load(package/"artifact_manifest.json"),load(package/"validation_selection.json");expected=compile_selection(load(candidates_path),load(intake_path),load(authorization_path));reject(manifest!={"schema":"worldmodel.platform-owned-validation-selection-package.v1","selection_id":record.get("selection_id"),"files":{"validation_selection.json":sha(package/"validation_selection.json")}},"validation selection package differs");reject(record!=expected,"validation selection identity differs");return {"package":manifest,"selection":record}

__all__=["POLICY","build_selection","compile_selection","inspect_selection"]
