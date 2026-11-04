from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical
PREDECESSOR="d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e";POLICY_SHA256="2620927ef50f938547c9bf316f971d5f83bdc113b8d5b71a3077eae3fa0d81f3"
class ExternalAlohaInsertionSourceError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalAlohaInsertionSourceError("source JSON differs") from error
 if not isinstance(value,dict):raise ExternalAlohaInsertionSourceError("source JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_external_aloha_insertion_source(predecessor_path:Path,contract_path:Path,cache_root:Path)->dict[str,Any]:
 predecessor=_load(predecessor_path);unsigned=dict(predecessor);stored=unsigned.pop("evidence_identity",None)
 if predecessor.get("schema")!="worldmodel.round659.packaging-regression-seal-evidence.v1" or predecessor.get("seal_gate_closed") is not True or stored!=PREDECESSOR or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalAlohaInsertionSourceError("Round 659 predecessor differs")
 if _sha(contract_path)!=POLICY_SHA256:raise ExternalAlohaInsertionSourceError("frozen source contract differs")
 contract=_load(contract_path)
 if contract.get("schema")!="worldmodel.round660.external-insertion-source-contract.v1" or contract.get("predecessor",{}).get("evidence_identity")!=stored:raise ExternalAlohaInsertionSourceError("source contract lineage differs")
 expected={row["path"]:row for row in contract["required_files"]};actual={path.relative_to(cache_root).as_posix():path for path in cache_root.rglob("*") if path.is_file()}
 if set(actual)!=set(expected):raise ExternalAlohaInsertionSourceError("cache file set differs")
 forbidden_extensions=set(contract["forbidden"]["extensions"]);certificates=[]
 for name,row in expected.items():
  path=actual[name]
  if any(name.startswith(prefix) for prefix in contract["forbidden"]["path_prefixes"]) or path.suffix.lower() in forbidden_extensions:raise ExternalAlohaInsertionSourceError("visual artifact exists")
  if path.stat().st_size!=row["bytes"] or _sha(path)!=row["sha256"]:raise ExternalAlohaInsertionSourceError("publisher artifact identity differs")
  certificates.append({"path":name,"bytes":row["bytes"],"sha256":row["sha256"],"kind":row["kind"]})
 info=_load(cache_root/"meta/info.json")
 state=info.get("features",{}).get("observation.state",{});action=info.get("features",{}).get("action",{})
 if info.get("robot_type")!="aloha" or info.get("total_episodes")!=50 or info.get("total_frames")!=20000 or info.get("fps")!=50 or state.get("shape")!=[14] or action.get("shape")!=[14]:raise ExternalAlohaInsertionSourceError("publisher metadata differs")
 card=(cache_root/"README.md").read_text(encoding="utf-8").lower()
 if "license: mit" not in card:raise ExternalAlohaInsertionSourceError("publisher license differs")
 result={"schema":"worldmodel.round660.external-insertion-source-certificate.v1","status":"immutable_public_structured_source_verified","predecessor_evidence_identity":stored,"dataset_id":contract["dataset"]["id"],"dataset_revision":contract["dataset"]["revision"],"dataset_license":contract["dataset"]["license"],"dataset_public":True,"dataset_gated":False,"task":contract["dataset"]["task"],"robot_type":info["robot_type"],"artifact_certificates":certificates,"publisher_file_count":len(certificates),"publisher_bytes_verified":sum(row["bytes"] for row in certificates),"data_shard_count":sum(row["kind"]=="structured_data" for row in certificates),"publisher_episode_count":info["total_episodes"],"publisher_frame_count":info["total_frames"],"fps":info["fps"],"state_dimension":state["shape"][0],"action_dimension":action["shape"][0],"video_files_downloaded":0,"visual_processing_performed":False,"split_materialized":False,"test_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 result["external_insertion_source_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalAlohaInsertionSourceError","verify_external_aloha_insertion_source"]
