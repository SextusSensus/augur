"""Content-addressed seed-role commitment without simulator or target access."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical
class ProtectedRoleCommitmentError(ValueError):pass
def execute(policy_path:Path,gate4_path:Path,output_path:Path)->dict[str,Any]:
 policy=json.loads(policy_path.read_text());gate4=json.loads(gate4_path.read_text());body=dict(gate4);identity=body.pop("evidence_identity",None)
 if identity!=policy["gate4_evidence_identity"] or identity!=hashlib.sha256(canonical(body)).hexdigest() or gate4.get("status")!="pass" or not gate4.get("train_only_qualified"):raise ProtectedRoleCommitmentError("Gate 4 qualification differs")
 roles={};all_seeds=[]
 for name,spec in policy["roles"].items():
  seeds=list(range(spec["seed_first"],spec["seed_last"]+1))
  if len(seeds)!=spec["count"]:raise ProtectedRoleCommitmentError("role count differs")
  roles[name]={"seed_first":seeds[0],"seed_last":seeds[-1],"count":len(seeds),"seed_sha256":hashlib.sha256(canonical(seeds)).hexdigest(),"physical_distribution":spec["physical_distribution"],"purpose":spec["purpose"]};all_seeds.extend(seeds)
 if len(all_seeds)!=len(set(all_seeds)) or len(all_seeds)!=policy["seed_namespace"]["count"]:raise ProtectedRoleCommitmentError("seed partition differs")
 excluded=policy["seed_namespace"]["development_train_seeds_excluded"]
 if any(excluded[0]<=seed<=excluded[1] for seed in all_seeds):raise ProtectedRoleCommitmentError("development seed reused")
 result={"schema":"worldmodel.round669.protected-role-commitment.v1","round":669,"gate":5,"status":"roles_frozen","gate4_evidence_identity":identity,"policy_sha256":hashlib.sha256(policy_path.read_bytes()).hexdigest(),"roles":roles,"seed_count":len(all_seeds),"seed_namespace_sha256":hashlib.sha256(canonical(all_seeds)).hexdigest(),"protected_roles_assigned":True,"protected_targets_materialized":False,"protected_outcomes_materialized":False,"calibration_targets_opened":False,"nominal_decision_outcomes_opened":False,"latent_shift_decision_outcomes_opened":False,"stress_outcomes_opened":False,"simulator_calls_performed":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 result["protected_role_commitment_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ProtectedRoleCommitmentError","execute"]
