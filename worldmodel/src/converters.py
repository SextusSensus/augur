"""Strict declarative conversion from external tabular trajectories."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import replace
from decimal import Decimal,InvalidOperation
from pathlib import Path
from typing import Any,Mapping,Sequence

from .benchmarks import _quantity,_state
from .contracts import Action,ContractValidationError,Observation,Outcome,TaskStatus
from .datasets import DATASET_SCHEMA_VERSION,DatasetManifest,EmbodimentDescription,Trajectory,TrajectoryStep,records_sha256,save_dataset
from .grounding import Dimension

CONVERTER_VERSION="0.1.0"
MAPPING_PROTOCOL="worldmodel-tabular-trajectory-mapping/1.0"
REQUIRED_FIELDS=("episode_id","split","step_index","task_family","timestamp","robot_x","robot_y","object_x","object_y","next_timestamp","next_robot_x","next_robot_y","next_object_x","next_object_y","goal_x","goal_y","velocity_x","velocity_y","duration","embodiment_id","actuator_gain","payload_ratio","contact_efficiency","reward","terminal","status")


def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _mapping(value:Any,label:str)->Mapping[str,Any]:
    if not isinstance(value,Mapping):raise ContractValidationError(f"{label} must be an object")
    return value
def _exact(value:Mapping[str,Any],allowed:set[str],label:str)->None:
    unknown=set(value)-allowed
    if unknown:raise ContractValidationError(f"{label} contains unknown fields: {sorted(unknown)}")
def _finite(row:Mapping[str,str],column:str,semantic:str)->float:
    try:value=float(row[column])
    except (KeyError,TypeError,ValueError) as exc:raise ContractValidationError(f"{semantic} is missing or nonnumeric in column {column}") from exc
    if not math.isfinite(value):raise ContractValidationError(f"{semantic} must be finite")
    return value


def validate_mapping(payload:Mapping[str,Any])->dict[str,Any]:
    _exact(payload,{"schema_version","source_file","format","frame","units","fields","task_values","status_values"},"mapping")
    if payload.get("schema_version")!=MAPPING_PROTOCOL or payload.get("format")!="csv" or payload.get("frame")!="world":raise ContractValidationError("mapping protocol, format, or frame is unsupported")
    if not isinstance(payload.get("source_file"),str) or not payload["source_file"]:raise ContractValidationError("mapping source_file is required")
    source_name=Path(payload["source_file"])
    if source_name.is_absolute() or len(source_name.parts)!=1 or source_name.name!=payload["source_file"]:raise ContractValidationError("mapping source_file must be a local filename without traversal")
    units=_mapping(payload.get("units"),"units");_exact(units,{"length","velocity","time"},"units")
    supported={"length":{"m":1.,"cm":.01},"velocity":{"m/s":1.,"cm/s":.01},"time":{"s":1.,"ms":.001}}
    for kind,values in supported.items():
        if units.get(kind) not in values:raise ContractValidationError(f"unknown {kind} unit {units.get(kind)!r}")
    fields=_mapping(payload.get("fields"),"fields");_exact(fields,set(REQUIRED_FIELDS),"fields")
    if set(fields)!=set(REQUIRED_FIELDS) or any(not isinstance(value,str) or not value for value in fields.values()) or len(set(fields.values()))!=len(fields):raise ContractValidationError("fields must map every canonical field to a unique source column")
    tasks=_mapping(payload.get("task_values"),"task_values");statuses=_mapping(payload.get("status_values"),"status_values")
    if set(tasks.values())!={"reach","push"} or set(statuses.values())!={"incomplete","complete","failed"}:raise ContractValidationError("task/status value maps are incomplete")
    return json.loads(json.dumps(payload))


def convert_tabular_dataset(source_directory:Path,output_directory:Path)->dict[str,Any]:
    source_directory=source_directory.resolve();output_directory=output_directory.resolve()
    if output_directory.exists():raise ContractValidationError("conversion output already exists")
    mapping_path=source_directory/"mapping.json";provenance_path=source_directory/"provenance.json"
    try:mapping=validate_mapping(json.loads(mapping_path.read_text(encoding="utf-8")));provenance=json.loads(provenance_path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("mapping or provenance is unreadable") from exc
    provenance=_mapping(provenance,"provenance");_exact(provenance,{"schema_version","dataset_id","dataset_version","producer","license","source_sha256","mapping_sha256"},"provenance")
    if provenance.get("schema_version")!="worldmodel-dataset-provenance/1.0":raise ContractValidationError("provenance schema is unsupported")
    for field in ("dataset_id","dataset_version","producer","license"):
        if not isinstance(provenance.get(field),str) or not provenance[field].strip():raise ContractValidationError(f"provenance {field} is required")
    source_path=source_directory/mapping["source_file"]
    if _sha(mapping_path)!=provenance.get("mapping_sha256"):raise ContractValidationError("mapping checksum mismatch")
    if _sha(source_path)!=provenance.get("source_sha256"):raise ContractValidationError("source checksum mismatch")
    with source_path.open(newline="",encoding="utf-8") as handle:reader=csv.DictReader(handle);rows=list(reader);columns=tuple(reader.fieldnames or ())
    missing=sorted(set(mapping["fields"].values())-set(columns))
    if missing:raise ContractValidationError(f"source is missing required columns: {missing}")
    if not rows:raise ContractValidationError("source contains no transitions")
    factors={"length":{"m":1.,"cm":.01}[mapping["units"]["length"]],"velocity":{"m/s":1.,"cm/s":.01}[mapping["units"]["velocity"]],"time":{"s":1.,"ms":.001}[mapping["units"]["time"]]};fields=mapping["fields"];tasks=mapping["task_values"];statuses=mapping["status_values"]
    parsed=[]
    for source_index,row in enumerate(rows,1):
        def text(name:str)->str:
            value=row.get(fields[name],"")
            if not isinstance(value,str) or not value.strip():raise ContractValidationError(f"{name} is missing at source row {source_index}")
            return value.strip()
        try:step_index=int(text("step_index"))
        except ValueError as exc:raise ContractValidationError(f"step_index is invalid at source row {source_index}") from exc
        task_raw=text("task_family");status_raw=text("status")
        if task_raw not in tasks or status_raw not in statuses:raise ContractValidationError(f"task/status value is unmapped at source row {source_index}")
        def number(name:str,kind:str|None=None)->float:
            raw=row.get(fields[name])
            try:value=Decimal(raw)
            except (InvalidOperation,TypeError) as exc:raise ContractValidationError(f"{name} is missing or nonnumeric in column {fields[name]}") from exc
            if not value.is_finite():raise ContractValidationError(f"{name} must be finite")
            scale=Decimal(str(factors[kind])) if kind else Decimal(1);result=float(value*scale)
            if not math.isfinite(result):raise ContractValidationError(f"{name} is outside the supported numeric range")
            return result
        optional_object={name:(None if row.get(fields[name],"").strip()=="" else number(name,"length")) for name in ("object_x","object_y","next_object_x","next_object_y")}
        terminal=text("terminal").lower()
        if terminal not in ("true","false","1","0"):raise ContractValidationError(f"terminal is invalid at source row {source_index}")
        parsed.append({"episode_id":text("episode_id"),"split":text("split"),"step_index":step_index,"task":tasks[task_raw],"timestamp":number("timestamp","time"),"robot":(number("robot_x","length"),number("robot_y","length")),"object":(optional_object["object_x"],optional_object["object_y"]),"next_timestamp":number("next_timestamp","time"),"next_robot":(number("next_robot_x","length"),number("next_robot_y","length")),"next_object":(optional_object["next_object_x"],optional_object["next_object_y"]),"goal":(number("goal_x","length"),number("goal_y","length")),"velocity":(number("velocity_x","velocity"),number("velocity_y","velocity")),"duration":number("duration","time"),"embodiment_id":text("embodiment_id"),"gain":number("actuator_gain"),"payload":number("payload_ratio"),"contact_efficiency":number("contact_efficiency"),"reward":number("reward"),"terminal":terminal in ("true","1"),"status":statuses[status_raw],"source_row":source_index})
    groups:dict[str,list[dict[str,Any]]]={};episode_splits:dict[str,str]={}
    for row in parsed:
        if row["split"] not in ("train","validation","test"):raise ContractValidationError(f"unknown split {row['split']!r}")
        if row["episode_id"] in episode_splits and episode_splits[row["episode_id"]]!=row["split"]:raise ContractValidationError(f"episode {row['episode_id']} leaks across splits")
        episode_splits[row["episode_id"]]=row["split"];groups.setdefault(row["episode_id"],[]).append(row)
    trajectories=[]
    for episode_id,episode_rows in groups.items():
        episode_rows.sort(key=lambda row:row["step_index"])
        if [row["step_index"] for row in episode_rows]!=list(range(len(episode_rows))):raise ContractValidationError(f"episode {episode_id} has duplicate or noncontiguous steps")
        if len({row["task"] for row in episode_rows})!=1 or len({row["embodiment_id"] for row in episode_rows})!=1:raise ContractValidationError(f"episode {episode_id} changes task or embodiment")
        steps=[]
        for index,row in enumerate(episode_rows):
            if row["duration"]<=0 or abs((row["next_timestamp"]-row["timestamp"])-row["duration"])>1e-9:raise ContractValidationError(f"episode {episode_id} has inconsistent duration at step {index}")
            object_position=None if row["task"]=="reach" else row["object"]
            next_object=None if row["task"]=="reach" else row["next_object"]
            if row["task"]=="push" and (None in object_position or None in next_object):raise ContractValidationError(f"push episode {episode_id} lacks object state")
            prior=replace(_state(episode_id,index,row["task"],row["robot"],object_position,row["timestamp"]),provenance=(f"external:{provenance['dataset_id']}",));next_state=replace(_state(episode_id,index+1,row["task"],row["next_robot"],next_object,row["next_timestamp"]),provenance=(f"external:{provenance['dataset_id']}",))
            if index and steps[-1].next_state!=prior:raise ContractValidationError(f"episode {episode_id} has broken state continuity at step {index}")
            action=Action(action_id=f"{episode_id}:action:{index}",actor_id="robot",verb="cartesian_velocity" if row["task"]=="reach" else "push_velocity",target_ids=("robot",) if row["task"]=="reach" else ("object",),parameters={"velocity":_quantity("command_velocity",row["velocity"],"m/s",Dimension.VELOCITY,frame="world"),"duration":_quantity("duration",row["duration"],"s",Dimension.TIME)})
            embodiment=EmbodimentDescription(row["embodiment_id"],"planar-point-robot",2,("cartesian_velocity",),1./row["duration"],"world",{"task_family":row["task"],"actuator_gain":row["gain"],"payload_ratio":row["payload"],"source_dataset":provenance["dataset_id"],"known_parameter_semantics":["actuator_gain","payload_ratio"]})
            observation=Observation(f"{episode_id}:observation:{index}","external-tabular-adapter",row["timestamp"],prior.entities,{},1.,(),(),{"source_kind":"external","frame":"world","length_unit":"m","mapping_protocol":MAPPING_PROTOCOL})
            status=TaskStatus(row["status"]);outcome=Outcome(f"{episode_id}:outcome:{index}",next_state,status,{},TaskStatus.COMPLETE,(),("converted external tabular outcome",))
            steps.append(TrajectoryStep(episode_id,index,observation,prior,action,embodiment,{"target_position":_quantity("target_position",row["goal"],"m",Dimension.LENGTH,frame="world")},next_state,row["reward"],outcome,row["terminal"],{"robot_position":True,"object_position":row["task"]=="push","target_position":True},("converted_external",),{"source_kind":"external","software_version":CONVERTER_VERSION,"configuration_id":provenance["dataset_id"],"random_seed":0,"control_dt_s":row["duration"],"contact_efficiency":row["contact_efficiency"] if row["task"]=="push" else None,"source_row":row["source_row"]}))
        trajectories.append(Trajectory(episode_id,episode_rows[0]["task"],tuple(steps)))
    trajectories.sort(key=lambda item:item.episode_id);split_ids={name:tuple(item.episode_id for item in trajectories if episode_splits[item.episode_id]==name) for name in ("train","validation","test")};task_counts:dict[str,int]={}
    for trajectory in trajectories:
        embodiment=trajectory.steps[0].embodiment.embodiment_id;key=f"{embodiment}/{trajectory.task_family}";task_counts[key]=task_counts.get(key,0)+1
    manifest=DatasetManifest(provenance["dataset_id"],provenance["dataset_version"],f"worldmodel-trajectory/{DATASET_SCHEMA_VERSION}","worldmodel.src.converters.convert_tabular_dataset",CONVERTER_VERSION,0,tuple(item.episode_id for item in trajectories),split_ids,task_counts,records_sha256(trajectories),provenance["license"],("Converted from strict external tabular mapping.","Source semantics remain the responsibility of the dataset producer."));save_dataset(output_directory,trajectories,manifest)
    report={"schema_version":"worldmodel-conversion-report/1.0","converter_version":CONVERTER_VERSION,"mapping_protocol":MAPPING_PROTOCOL,"source_sha256":provenance["source_sha256"],"mapping_sha256":provenance["mapping_sha256"],"canonical_record_sha256":manifest.record_sha256,"episodes":len(trajectories),"transitions":sum(len(x.steps) for x in trajectories),"split_episode_counts":{name:len(values) for name,values in split_ids.items()},"unit_transforms":{"length":f"{mapping['units']['length']}->m","velocity":f"{mapping['units']['velocity']}->m/s","time":f"{mapping['units']['time']}->s"},"inferred_fields":[],"dropped_fields":sorted(set(columns)-set(fields.values())),"license":provenance["license"],"producer":provenance["producer"]};(output_directory/"conversion_report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");return report


__all__=["CONVERTER_VERSION","MAPPING_PROTOCOL","REQUIRED_FIELDS","convert_tabular_dataset","validate_mapping"]
