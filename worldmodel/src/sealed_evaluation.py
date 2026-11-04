"""Seal future-test identity separately from learning and open it evaluation-only."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .portable_semantics import derive_portable_semantics
from .recursive_onboarding import validate_dataset
from .streaming_coverage import sha
RESERVATION_SCHEMA="worldmodel-sealed-evaluation-reservation/1.0"
def canonical(value:Any)->bytes:return(json.dumps(value,separators=(",",":"),sort_keys=True)+"\n").encode()
def _load(path:Path,label:str):
 try:return json.loads(path.read_text())
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _dependency_paths(manifest_path:Path,dataset:Mapping[str,Any]):
 root=manifest_path.parent.resolve();result={}
 for item in dataset["artifacts"]:
  relative=Path(item["path"])
  if relative.is_absolute():raise ContractValidationError("evaluation dependency must be relative")
  path=(root/relative).resolve()
  if path==root or root not in path.parents:raise ContractValidationError("evaluation dependency escapes source directory")
  if not path.is_file()or sha(path)!=item["sha256"]:raise ContractValidationError(f"evaluation dependency integrity failure: {item['role']}")
  result[item["role"]]=(path,item)
 return result
def validate_reservation_payload(reservation:Mapping[str,Any]):
 if not isinstance(reservation,Mapping)or set(reservation)!={"schema_version","learning_artifact_hashes","test_artifact","lineage","split_audit","status","reservation_id"}or reservation.get("schema_version")!=RESERVATION_SCHEMA:raise ContractValidationError("invalid sealed evaluation reservation schema")
 identity=reservation["reservation_id"];without={key:value for key,value in reservation.items()if key!="reservation_id"}
 if not isinstance(identity,str)or identity!=hashlib.sha256(canonical(without)).hexdigest()[:16]:raise ContractValidationError("sealed evaluation reservation identity mismatch")
 hashes=reservation["learning_artifact_hashes"]
 if set(hashes)!={"fit_observational","fit_on_policy","calibration"}or not all(isinstance(value,str)and len(value)==64 for value in hashes.values()):raise ContractValidationError("sealed reservation learning identities are incomplete")
 test=reservation["test_artifact"]
 if set(test)!={"sha256","bytes","records"}or not isinstance(test["sha256"],str)or len(test["sha256"])!=64 or not all(isinstance(test[key],int)and not isinstance(test[key],bool)and test[key]>0 for key in("bytes","records")):raise ContractValidationError("sealed reservation test identity is invalid")
 expected={"sealed":True,"opened":False,"test_bytes_present":False,"training_access_allowed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}
 if reservation["status"]!=expected:raise ContractValidationError("sealed reservation status boundary differs")
 return json.loads(json.dumps(reservation))
def reserve_evaluation(learning_manifest_path:Path,combined_manifest_path:Path,combined_policy_path:Path,output:Path):
 learning_manifest_path=learning_manifest_path.resolve();combined_manifest_path=combined_manifest_path.resolve();combined_policy_path=combined_policy_path.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("reservation output exists; overwrite disabled")
 learning=validate_dataset(_load(learning_manifest_path,"learning manifest"));combined=validate_dataset(_load(combined_manifest_path,"combined evaluation manifest"));policy=_load(combined_policy_path,"combined evaluation policy")
 if learning["roles"]["test"]!=0 or combined["roles"]["test"]<=0:raise ContractValidationError("reservation requires zero learning-test records and nonempty combined test role")
 learning_paths=_dependency_paths(learning_manifest_path,learning);combined_paths=_dependency_paths(combined_manifest_path,combined)
 for role in("fit_observational","fit_on_policy","calibration"):
  if learning["roles"][role]!=combined["roles"][role]or learning_paths[role][1]["sha256"]!=combined_paths[role][1]["sha256"]:raise ContractValidationError("combined evaluation source changes a learning role")
 if set(combined_paths)!={"fit_observational","fit_on_policy","calibration","test"}:raise ContractValidationError("combined evaluation source must contain exactly four roles")
 if policy.get("lineage",{}).get("record_derived_dataset_manifest")!=sha(combined_manifest_path):raise ContractValidationError("combined evaluation policy lineage mismatch")
 audit=derive_portable_semantics(combined_manifest_path,combined,policy);test_path,test_identity=combined_paths["test"]
 learning_hashes={role:learning_paths[role][1]["sha256"]for role in("fit_observational","fit_on_policy","calibration")}
 reservation={"schema_version":RESERVATION_SCHEMA,"learning_artifact_hashes":learning_hashes,"test_artifact":{"sha256":test_identity["sha256"],"bytes":test_path.stat().st_size,"records":combined["roles"]["test"]},"lineage":{"learning_manifest":sha(learning_manifest_path),"combined_manifest":sha(combined_manifest_path),"combined_policy":sha(combined_policy_path)},"split_audit":{"programs":audit["programs"],"causal_groups":audit["split_isolation"]["causal_groups"],"cross_role_causal_groups":0,"cross_role_initial_states":0,"cross_role_trajectory_digests":0,"near_initial_state_pairs":0,"near_trajectory_pairs":0,"pairs_evaluated":audit["near_duplicate_isolation"]["cross_role_same_mechanism_pairs_evaluated"]},"status":{"sealed":True,"opened":False,"test_bytes_present":False,"training_access_allowed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}}
 reservation["reservation_id"]=hashlib.sha256(canonical(reservation)).hexdigest()[:16];validate_reservation_payload(reservation);output.mkdir(parents=True);(output/"reservation.json").write_bytes(canonical(reservation));manifest={"schema_version":"worldmodel-sealed-evaluation-artifact-manifest/1.0","files":{"reservation.json":sha(output/"reservation.json")}};(output/"artifact_manifest.json").write_bytes(canonical(manifest));return{"reservation_id":reservation["reservation_id"],"output":str(output),"test_records":reservation["test_artifact"]["records"],"status":reservation["status"]}
def inspect_reservation(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","reservation artifact manifest")
 if set(manifest.get("files",{}))!={"reservation.json"}or sha(directory/"reservation.json")!=manifest["files"]["reservation.json"]:raise ContractValidationError("reservation artifact integrity failure")
 reservation=validate_reservation_payload(_load(directory/"reservation.json","reservation"));return{"reservation_id":reservation["reservation_id"],"test_artifact":reservation["test_artifact"],"split_audit":reservation["split_audit"],"status":reservation["status"],"artifacts_verified":1}
def open_evaluation(reservation_directory:Path,test_artifact:Path,output:Path):
 reservation_directory=reservation_directory.resolve();test_artifact=test_artifact.resolve();output=output.resolve();inspection=inspect_reservation(reservation_directory);reservation=_load(reservation_directory/"reservation.json","reservation")
 if output.exists():raise ContractValidationError("evaluation opening output exists; overwrite disabled")
 if not test_artifact.is_file()or sha(test_artifact)!=reservation["test_artifact"]["sha256"]or test_artifact.stat().st_size!=reservation["test_artifact"]["bytes"]:raise ContractValidationError("test artifact does not match sealed reservation")
 output.mkdir(parents=True);target=output/"test_records.jsonl";shutil.copyfile(test_artifact,target);report={"schema_version":"worldmodel-evaluation-opening/1.0","reservation_id":reservation["reservation_id"],"test_artifact_sha256":sha(target),"test_records":reservation["test_artifact"]["records"],"status":{"opened":True,"evaluation_only":True,"training_access_allowed":False,"training_started":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}};report["opening_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];(output/"opening_report.json").write_bytes(canonical(report));manifest={"schema_version":"worldmodel-evaluation-opening-manifest/1.0","files":{name:sha(output/name)for name in("test_records.jsonl","opening_report.json")}};(output/"artifact_manifest.json").write_bytes(canonical(manifest));return{"opening_id":report["opening_id"],"output":str(output),"test_records":report["test_records"],"status":report["status"]}
__all__=["inspect_reservation","open_evaluation","reserve_evaluation","validate_reservation_payload"]
