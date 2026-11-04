from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.variable_scene_reasoning_contract import canonical
GATE1_ID="5eb31e8f26b6191680b1cef8a94f1d653211981f5b0a08746dab2dd4a7bbd38f"
class FreshPhysicalDecisionSeedRoleError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionSeedRoleError("seed-role JSON root differs")
 return value
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _ids(row:dict[str,Any])->np.ndarray:return np.arange(row["first"],row["last"]+1,dtype=np.int64)
def _id_sha(ids:np.ndarray)->str:return hashlib.sha256(np.asarray(ids,dtype="<i8").tobytes()).hexdigest()
def commit_fresh_physical_decision_seed_roles(gate1_path:Path,campaign_path:Path,policy_path:Path)->dict[str,Any]:
 gate1=_load(gate1_path);campaign=_load(campaign_path);policy=_load(policy_path)
 if not(gate1.get("schema")=="worldmodel.round667.fresh-physical-decision-campaign-evidence.v1" and gate1.get("status")=="pass" and gate1.get("evidence_identity")==GATE1_ID and _self_valid(gate1)):raise FreshPhysicalDecisionSeedRoleError("Gate 1 evidence differs")
 if campaign.get("fresh_campaign_receipt_id")!=policy.get("fresh_campaign_receipt_id") or campaign.get("fresh_roles")!={name:row["count"] for name,row in policy["roles"].items()}:raise FreshPhysicalDecisionSeedRoleError("campaign role counts differ")
 roles={};all_ids=[]
 for name,row in policy["roles"].items():
  ids=_ids(row)
  if len(ids)!=row["count"]:raise FreshPhysicalDecisionSeedRoleError("role range differs")
  all_ids.extend(ids.tolist());roles[name]={"first":row["first"],"last":row["last"],"count":row["count"],"protected":row["protected"],"seed_ids_sha256":_id_sha(ids)}
 namespace=np.arange(policy["seed_namespace"]["first"],policy["seed_namespace"]["last"]+1,dtype=np.int64)
 if len(all_ids)!=400 or len(set(all_ids))!=400 or sorted(all_ids)!=namespace.tolist():raise FreshPhysicalDecisionSeedRoleError("seed partition differs")
 result={"schema":"worldmodel.round667.fresh-physical-decision-seed-role-commitment.v1","status":"all_seed_roles_committed_before_simulator_calls","gate1_evidence_identity":GATE1_ID,"fresh_campaign_receipt_id":campaign["fresh_campaign_receipt_id"],"assignment":policy["assignment"],"seed_namespace":policy["seed_namespace"],"seed_namespace_sha256":_id_sha(namespace),"roles":roles,"all_seeds_unique":True,"all_seeds_covered_exactly_once":True,"role_changes_after_collection_forbidden":True,"simulator_calls_performed":False,"data_collected":False,"protected_targets_materialized":False,"protected_targets_opened":False,"training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["seed_role_commitment_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FreshPhysicalDecisionSeedRoleError","commit_fresh_physical_decision_seed_roles"]
