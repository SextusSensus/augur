"""Portable structural provenance for causal physical-trial clusters."""
from __future__ import annotations
import hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha
SCHEMA="worldmodel-trial-provenance-input/1.0"
ARTIFACT_KEYS={"path","sha256"};TRIAL_KEYS={"causal_group_id","trial_id","session_id","reset_event_id","started_at","ended_at","reset_evidence","raw_log","environment_snapshot"}
def _load(path:Path,label:str):
 try:return json.loads(path.read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _time(value):
 if not isinstance(value,str)or not value.endswith("Z"):raise ContractValidationError("trial timestamps must be UTC Z strings")
 try:return datetime.fromisoformat(value[:-1]+"+00:00")
 except ValueError as exc:raise ContractValidationError("trial timestamp is invalid")from exc
def _artifact(source:Path,value:Any,label:str):
 if not isinstance(value,Mapping)or set(value)!=ARTIFACT_KEYS or not isinstance(value["path"],str)or not value["path"]:raise ContractValidationError(f"{label} artifact identity is invalid")
 relative=Path(value["path"])
 if relative.is_absolute():raise ContractValidationError(f"{label} artifact path must be relative")
 path=(source/relative).resolve()
 if path==source or source not in path.parents:raise ContractValidationError(f"{label} artifact escapes source directory")
 if not path.is_file()or not isinstance(value["sha256"],str)or sha(path)!=value["sha256"]:raise ContractValidationError(f"{label} artifact integrity failure")
 return path
def _test_groups(manifest_path:Path,test_path:Path):
 manifest=_load(manifest_path,"combined dataset manifest")
 if sha(test_path)!=next((x.get("sha256")for x in manifest.get("artifacts",[])if x.get("role")=="test"),None):raise ContractValidationError("test artifact does not match combined dataset manifest")
 groups=set();records=0
 with test_path.open(encoding="utf-8")as stream:
  for line in stream:
   try:row=json.loads(line)
   except json.JSONDecodeError as exc:raise ContractValidationError("test record is malformed")from exc
   if row.get("role")!="test"or not isinstance(row.get("causal_group_id"),str)or not row["causal_group_id"]:raise ContractValidationError("test record lacks causal group provenance")
   groups.add(row["causal_group_id"]);records+=1
 if records!=manifest.get("roles",{}).get("test")or not groups:raise ContractValidationError("test provenance population differs from manifest")
 return groups,records
def create_provenance(manifest_path:Path,test_path:Path,collection_path:Path,trials_path:Path,source_dir:Path,output:Path):
 manifest_path=manifest_path.resolve();test_path=test_path.resolve();collection_path=collection_path.resolve();trials_path=trials_path.resolve();source_dir=source_dir.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("provenance output exists; overwrite disabled")
 groups,records=_test_groups(manifest_path,test_path);collection=_load(collection_path,"collection manifest");trials=_load(trials_path,"trial manifest")
 expected_collection={"schema_version","dataset_manifest_sha256","test_artifact_sha256","source_kind","facility_id","device_identity_sha256","firmware_sha256","protocol_sha256","operator_identity_sha256","calibration","clock_sync_evidence","attestation"}
 if not isinstance(collection,Mapping)or set(collection)!=expected_collection or collection.get("schema_version")!=SCHEMA:raise ContractValidationError("collection manifest fields differ")
 if collection["dataset_manifest_sha256"]!=sha(manifest_path)or collection["test_artifact_sha256"]!=sha(test_path):raise ContractValidationError("collection dataset lineage mismatch")
 if collection["source_kind"]not in("analytical_fixture","physical_robot")or not all(isinstance(collection[k],str)and collection[k]for k in("facility_id","device_identity_sha256","firmware_sha256","protocol_sha256","operator_identity_sha256")):raise ContractValidationError("collection identity is invalid")
 if any(len(collection[k])!=64 for k in("device_identity_sha256","firmware_sha256","protocol_sha256","operator_identity_sha256")):raise ContractValidationError("collection cryptographic identity is invalid")
 calibration=collection["calibration"]
 if not isinstance(calibration,Mapping)or set(calibration)!={"valid_from","valid_until","artifact"}:raise ContractValidationError("calibration contract differs")
 valid_from=_time(calibration["valid_from"]);valid_until=_time(calibration["valid_until"])
 if valid_from>=valid_until:raise ContractValidationError("calibration validity interval is invalid")
 attestation=collection["attestation"]
 if not isinstance(attestation,Mapping)or set(attestation)!={"mode","artifact"}or attestation["mode"]!="self_attested":raise ContractValidationError("only explicitly self-attested provenance is supported")
 evidence=[("calibration",calibration["artifact"]),("clock_sync",collection["clock_sync_evidence"]),("attestation",attestation["artifact"])];paths={label:_artifact(source_dir,value,label)for label,value in evidence}
 if not isinstance(trials,list)or len(trials)!=len(groups):raise ContractValidationError("trial count must exactly match causal groups")
 seen={key:set()for key in("causal_group_id","trial_id","reset_event_id","raw_log_sha256")};intervals={};normalized=[]
 for trial in trials:
  if not isinstance(trial,Mapping)or set(trial)!=TRIAL_KEYS:raise ContractValidationError("trial fields differ")
  start=_time(trial["started_at"]);end=_time(trial["ended_at"])
  if start>=end or start<valid_from or end>valid_until:raise ContractValidationError("trial falls outside ordered calibration-valid time")
  for key in("causal_group_id","trial_id","session_id","reset_event_id"):
   if not isinstance(trial[key],str)or not trial[key]:raise ContractValidationError("trial identity is invalid")
  for key in("causal_group_id","trial_id","reset_event_id"):
   if trial[key]in seen[key]:raise ContractValidationError(f"duplicate {key}")
   seen[key].add(trial[key])
  artifacts={}
  for key in("reset_evidence","raw_log","environment_snapshot"):
   path=_artifact(source_dir,trial[key],f"{trial['trial_id']} {key}");paths[f"{trial['trial_id']}:{key}"]=path;artifacts[key]=trial[key]
  raw_sha=artifacts["raw_log"]["sha256"]
  if raw_sha in seen["raw_log_sha256"]:raise ContractValidationError("raw log reused across causal trials")
  seen["raw_log_sha256"].add(raw_sha);intervals.setdefault(trial["session_id"],[]).append((start,end))
  normalized.append({**{k:trial[k]for k in("causal_group_id","trial_id","session_id","reset_event_id","started_at","ended_at")},**artifacts})
 if seen["causal_group_id"]!=groups:raise ContractValidationError("trials do not exactly cover test causal groups")
 for values in intervals.values():
  values.sort()
  if any(left[1]>right[0]for left,right in zip(values,values[1:])):raise ContractValidationError("trial intervals overlap within a session")
 copied={};rewrites={}
 for label,path in sorted(paths.items()):
  digest=sha(path);name=f"{digest}-{path.name}";copied[name]=path;rewrites[label]={"path":f"evidence/{name}","sha256":digest}
 collection_out={**collection,"calibration":{**calibration,"artifact":rewrites["calibration"]},"clock_sync_evidence":rewrites["clock_sync"],"attestation":{"mode":"self_attested","artifact":rewrites["attestation"]}}
 trials_out=[]
 for trial in normalized:
  trials_out.append({**{k:trial[k]for k in("causal_group_id","trial_id","session_id","reset_event_id","started_at","ended_at")},**{key:rewrites[f"{trial['trial_id']}:{key}"]for key in("reset_evidence","raw_log","environment_snapshot")}})
 status={"structural_provenance_complete":True,"portable_evidence_ingested":True,"physical_trials_declared":collection["source_kind"]=="physical_robot","external_attestation_verified":False,"physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False}
 payload={"schema_version":"worldmodel-trial-provenance-package/1.0","lineage":{"dataset_manifest_sha256":sha(manifest_path),"test_artifact_sha256":sha(test_path),"collection_input_sha256":sha(collection_path),"trials_input_sha256":sha(trials_path)},"population":{"test_records":records,"causal_groups":len(groups),"trials":len(trials_out),"sessions":len(intervals)},"collection":collection_out,"trials":trials_out,"status":status};payload["provenance_id"]=hashlib.sha256(canonical(payload)).hexdigest()[:16]
 output.mkdir(parents=True);(output/"evidence").mkdir()
 for name,path in copied.items():shutil.copyfile(path,output/"evidence"/name)
 (output/"provenance.json").write_bytes(canonical(payload));files={str(p.relative_to(output)).replace("\\","/"):sha(p)for p in output.rglob("*")if p.is_file()};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-trial-provenance-artifact-manifest/1.0","files":files}));return{"provenance_id":payload["provenance_id"],"output":str(output),"population":payload["population"],"status":status}
def inspect_provenance(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","provenance artifact manifest");files=manifest.get("files",{})
 if not isinstance(files,Mapping)or"provenance.json"not in files or any(not(directory/name).is_file()or sha(directory/name)!=digest for name,digest in files.items()):raise ContractValidationError("provenance package integrity failure")
 payload=_load(directory/"provenance.json","provenance package");identity=payload.get("provenance_id")
 if identity!=hashlib.sha256(canonical({k:v for k,v in payload.items()if k!="provenance_id"})).hexdigest()[:16]:raise ContractValidationError("provenance package identity mismatch")
 status=payload.get("status",{});source_kind=payload.get("collection",{}).get("source_kind")
 expected_status={"structural_provenance_complete":True,"portable_evidence_ingested":True,"physical_trials_declared":source_kind=="physical_robot","external_attestation_verified":False,"physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False}
 if status!=expected_status:raise ContractValidationError("provenance authority boundary differs")
 references=[payload["collection"]["calibration"]["artifact"],payload["collection"]["clock_sync_evidence"],payload["collection"]["attestation"]["artifact"]]+[trial[key]for trial in payload["trials"]for key in("reset_evidence","raw_log","environment_snapshot")]
 referenced=set()
 for item in references:
  if not isinstance(item,Mapping)or set(item)!=ARTIFACT_KEYS or not isinstance(item["path"],str)or not item["path"].startswith("evidence/")or item["path"]not in files or files[item["path"]]!=item["sha256"]:raise ContractValidationError("packaged provenance evidence reference mismatch")
  referenced.add(item["path"])
 if referenced!=set(files)-{"provenance.json"}:raise ContractValidationError("packaged provenance evidence set differs")
 return{"provenance_id":identity,"population":payload["population"],"collection":{"source_kind":payload["collection"]["source_kind"],"facility_id":payload["collection"]["facility_id"],"attestation_mode":payload["collection"]["attestation"]["mode"]},"status":payload["status"],"artifacts_verified":len(files)}
__all__=["create_provenance","inspect_provenance"]
