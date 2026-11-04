from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.variable_scene_reasoning_contract import canonical
GATE2_ID="017457471738f77d2904a7bde9fc67ffd405625829df060a98af1cda0d3d4dc9"
class FeasibleRobustDecisionSeedRoleError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionSeedRoleError("JSON root differs")
 return value
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def id_sha(values):return hashlib.sha256(np.asarray(values,dtype="<i8").tobytes()).hexdigest()
def commit(gate2_path:Path,policy_path:Path)->dict:
 gate2=load(gate2_path);policy=load(policy_path)
 if gate2.get("evidence_identity")!=GATE2_ID or gate2.get("status")!="pass" or not valid(gate2):raise FeasibleRobustDecisionSeedRoleError("Gate 2 differs")
 if policy.get("gate2_evidence_identity")!=GATE2_ID:raise FeasibleRobustDecisionSeedRoleError("policy lineage differs")
 namespace=policy["campaign_namespace"];expected=list(range(namespace["first"],namespace["last"]+1));all_ids=[];roles={}
 for name,row in policy["roles"].items():
  ids=list(range(row["first"],row["last"]+1))
  if len(ids)!=row["count"]:raise FeasibleRobustDecisionSeedRoleError("role count differs")
  all_ids.extend(ids);roles[name]={**row,"seed_ids_sha256":id_sha(ids)}
 development=set(range(policy["development_feasibility_seeds"]["first"],policy["development_feasibility_seeds"]["last"]+1))
 if len(expected)!=namespace["count"] or sorted(all_ids)!=expected or len(set(all_ids))!=len(all_ids) or development.intersection(all_ids):raise FeasibleRobustDecisionSeedRoleError("partition differs")
 result={"schema":"worldmodel.round668.seed-role-commitment.v1","status":"campaign_roles_committed_before_campaign_simulator_calls","gate2_evidence_identity":GATE2_ID,"development_feasibility_seeds":policy["development_feasibility_seeds"],"campaign_namespace":namespace,"campaign_namespace_sha256":id_sha(expected),"roles":roles,"all_campaign_seeds_unique":True,"all_campaign_seeds_covered_once":True,"development_seeds_excluded":True,"role_changes_forbidden":policy["role_changes_after_first_campaign_simulator_call_forbidden"],"campaign_simulator_calls_performed":False,"campaign_data_collected":False,"protected_targets_materialized":False,"protected_targets_opened":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["seed_role_commitment_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FeasibleRobustDecisionSeedRoleError","commit"]
