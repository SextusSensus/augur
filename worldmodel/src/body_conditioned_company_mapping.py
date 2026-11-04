"""Configuration-only company embodiment mapping for body-conditioned graph data."""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

SCHEMA="worldmodel.body-conditioned-company-mapping.v1"
COMPILED_SCHEMA="worldmodel.compiled-body-conditioned-company-mapping.v1"
ROOT=Path(__file__).resolve().parents[1]
HEX64=re.compile(r"[0-9a-f]{64}")
UNITS={"length":"m","velocity":"m/s","angle":"rad","angular_velocity":"rad/s","mass":"kg","force":"N","effort":"N*m","impulse":"N*s","time":"s"}
CAPACITIES={"bodies":16,"relations":64,"joints":32,"contacts":32,"action_channels":32,"goal_channels":16}
CHANNEL_UNITS={"m","m/s","rad","rad/s","N","N*m","N*s","unitless","boolean"}
FRAMES={"body-local","joint-local","world","goal-relative","invariant"}
ACTION_SEMANTICS={"joint_effort","joint_velocity","joint_position","base_linear_velocity","base_angular_velocity","base_wrench","gripper_position","gripper_effort","binary_command"}
GOAL_SEMANTICS={"target_position","target_orientation","target_linear_velocity","target_angular_velocity","target_joint_position","target_distance","target_contact_mode","task_scalar"}


def _bytes(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def _load(path:Path)->Mapping[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("company mapping is unreadable") from exc
    _reject(not isinstance(value,dict),"company mapping root differs");return value


def _taxonomy(raw:Any,label:str,required:bool=True)->dict[str,int]:
    _reject(not isinstance(raw,dict) or (required and not raw),f"{label} taxonomy differs");result={}
    for name,index in raw.items():
      _reject(not isinstance(name,str) or not name or not isinstance(index,int) or isinstance(index,bool) or not 0<=index<=255,f"{label} taxonomy entry differs");result[name]=index
    _reject(len(set(result.values()))!=len(result),f"{label} taxonomy values collide");return dict(sorted(result.items()))


def _channels(raw:Any,maximum:int,kind:str)->tuple[list[dict[str,Any]],list[bool]]:
    _reject(not isinstance(raw,list) or not raw,f"{kind} channels differ");seen_indices=set();seen_names=set();result=[];allowed=ACTION_SEMANTICS if kind=="action" else GOAL_SEMANTICS
    expected={"index","name","semantic","unit","frame","lower","upper","required_capability","enabled"} if kind=="action" else {"index","name","semantic","unit","frame","tolerance_min","enabled"}
    for raw_item in raw:
      _reject(not isinstance(raw_item,dict) or set(raw_item)!=expected,f"{kind} channel fields differ");item=dict(raw_item);index=item["index"]
      _reject(not isinstance(index,int) or isinstance(index,bool) or not 0<=index<maximum or index in seen_indices,f"{kind} channel index differs");seen_indices.add(index)
      _reject(not isinstance(item["name"],str) or not item["name"] or item["name"] in seen_names,f"{kind} channel name differs");seen_names.add(item["name"])
      _reject(item["semantic"] not in allowed or item["unit"] not in CHANNEL_UNITS or item["frame"] not in FRAMES or type(item["enabled"]) is not bool,f"{kind} channel semantics differ")
      if kind=="action":
        _reject(not isinstance(item["required_capability"],str) or not item["required_capability"],"action capability differs")
        _reject(any(not isinstance(item[x],(int,float)) or isinstance(item[x],bool) or not math.isfinite(item[x]) for x in ("lower","upper")) or item["lower"]>item["upper"],"action channel bounds differ")
      else:_reject(not isinstance(item["tolerance_min"],(int,float)) or isinstance(item["tolerance_min"],bool) or not math.isfinite(item["tolerance_min"]) or item["tolerance_min"]<0,"goal tolerance differs")
      result.append(item)
    result.sort(key=lambda x:x["index"]);mask=[False]*maximum
    for item in result:mask[item["index"]]=item["enabled"]
    _reject(not any(mask),f"{kind} mapping enables no channels");return result,mask


def compile_company_mapping(config_path:Path,output_directory:Path)->dict[str,Any]:
    config_path=config_path.resolve();value=_load(config_path);expected={"schema","mapping_name","company","protocol_identity","embodiment_id","capability_manifest_sha256","frame_id","units","capacities","taxonomies","action_channels","goal_channels","authority"}
    _reject(set(value)!=expected or value["schema"]!=SCHEMA,"company mapping fields or schema differ")
    for field in ("mapping_name","company","protocol_identity","embodiment_id","frame_id"):_reject(not isinstance(value[field],str) or not value[field],f"company mapping {field} differs")
    _reject(not isinstance(value["capability_manifest_sha256"],str) or HEX64.fullmatch(value["capability_manifest_sha256"]) is None,"capability manifest identity differs")
    _reject(value["units"]!=UNITS,"company mapping units differ");_reject(value["capacities"]!=CAPACITIES,"company mapping capacities differ")
    tax=value["taxonomies"];_reject(not isinstance(tax,dict) or set(tax)!={"body_types","relation_types","joint_types","contact_modes"},"taxonomy families differ")
    taxonomies={name:_taxonomy(tax[name],name) for name in tax};_reject(taxonomies["contact_modes"]!={"separate":0,"slip":2,"stick":1},"contact mode taxonomy differs")
    actions,action_mask=_channels(value["action_channels"],32,"action");goals,goal_mask=_channels(value["goal_channels"],16,"goal")
    authority={"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False};_reject(value["authority"]!=authority,"company mapping authority differs")
    scientific={"schema":COMPILED_SCHEMA,"source_sha256":_sha(config_path),"mapping_name":value["mapping_name"],"company":value["company"],"protocol_identity":value["protocol_identity"],"embodiment_id":value["embodiment_id"],"capability_manifest_sha256":value["capability_manifest_sha256"],"frame_id":value["frame_id"],"units":UNITS,"capacities":CAPACITIES,"taxonomies":taxonomies,"action_channels":actions,"action_mask":action_mask,"goal_channels":goals,"goal_mask":goal_mask,"authority":authority}
    mapping_id=hashlib.sha256(_bytes(scientific)).hexdigest();compiled={**scientific,"mapping_id":mapping_id};output_directory=output_directory.resolve()
    _reject(output_directory!=ROOT and ROOT not in output_directory.parents,"mapping output escapes workspace");_reject(output_directory.exists(),"mapping output already exists");temporary=output_directory.with_name(output_directory.name+".tmp-"+mapping_id[:16]);_reject(temporary.exists(),"temporary mapping output exists")
    files={"source_mapping.json":config_path.read_bytes(),"compiled_mapping.json":_bytes(compiled),"status.json":_bytes({"compiled":True,"configuration_only":True,"training_executed":False,"physical_execution_authorized":False})}
    try:
      temporary.mkdir(parents=True)
      for name,data in files.items():(temporary/name).write_bytes(data)
      manifest={"schema":"worldmodel.compiled-body-conditioned-company-mapping-manifest.v1","mapping_id":mapping_id,"files":{name:_sha(temporary/name) for name in sorted(files)}};(temporary/"artifact_manifest.json").write_bytes(_bytes(manifest));temporary.rename(output_directory)
    except Exception:
      if temporary.exists():shutil.rmtree(temporary)
      raise
    return inspect_company_mapping(output_directory)


def inspect_company_mapping(directory:Path)->dict[str,Any]:
    directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json");compiled=_load(directory/"compiled_mapping.json");source=_load(directory/"source_mapping.json");status=_load(directory/"status.json")
    files={p.name:_sha(p) for p in directory.iterdir() if p.name!="artifact_manifest.json"};_reject(manifest!={"schema":"worldmodel.compiled-body-conditioned-company-mapping-manifest.v1","mapping_id":compiled.get("mapping_id"),"files":files},"compiled mapping manifest differs")
    _reject(compiled.get("source_sha256")!=_sha(directory/"source_mapping.json"),"compiled mapping source lineage differs");_reject(status!={"compiled":True,"configuration_only":True,"training_executed":False,"physical_execution_authorized":False},"compiled mapping status differs")
    _reject(source.get("embodiment_id")!=compiled.get("embodiment_id") or source.get("capability_manifest_sha256")!=compiled.get("capability_manifest_sha256"),"compiled mapping identity differs")
    scientific={k:v for k,v in compiled.items() if k!="mapping_id"};_reject(compiled.get("mapping_id")!=hashlib.sha256(_bytes(scientific)).hexdigest(),"compiled mapping identity receipt differs")
    return {"mapping_id":compiled["mapping_id"],"embodiment_id":compiled["embodiment_id"],"action_mask":compiled["action_mask"],"goal_mask":compiled["goal_mask"],"enabled_action_channels":sum(compiled["action_mask"]),"enabled_goal_channels":sum(compiled["goal_mask"]),"status":status}


__all__=["compile_company_mapping","inspect_company_mapping"]
