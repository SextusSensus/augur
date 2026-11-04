from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
ROUND643_SEAL="f399c0d471c07ca9f56e188e6e699fb846844bff14e9bfdbc0b5d08e7059e94c"
ALGORITHMS=["Ed25519"]
ROLES=["campaign_owner","hardware_operator","independent_evaluator","safety_approver"]
SEPARATION=["campaign_owner!=independent_evaluator","campaign_owner!=safety_approver","hardware_operator!=independent_evaluator","hardware_operator!=safety_approver"]
QUORUM={"external_root_signatures_required":2,"distinct_root_owners_required":2}
REVOCATION={"required":True,"maximum_status_age_seconds":86400,"fail_closed_when_unavailable":True}
BOUNDARY={"external_anchor_required":True,"repository_self_anchor_permitted":False,"development_keys_permitted_for_testing":True,"development_keys_production_trusted":False}
AUTHORITY={"training_permitted":False,"network_access_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class TrustPolicyError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise TrustPolicyError(label+" fields differ")
 return v
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise TrustPolicyError("trust policy time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise TrustPolicyError("trust policy time differs") from exc
def verify_predecessor(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round643.packaging-regression-seal-evidence.v1" or value.get("status")!="pass" or value.get("gate")!=10 or value.get("seal_gate_closed") is not True or stored!=ROUND643_SEAL or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise TrustPolicyError("Round 643 seal differs")
 return value
def compile_trust_policy(predecessor_path:Path,policy_path:Path)->dict[str,Any]:
 verify_predecessor(predecessor_path);policy=json.loads(policy_path.read_text(encoding="utf-8"));exact(policy,{"schema","round643_seal_identity","policy_id","policy_owner","issued_at_utc","expires_at_utc","accepted_algorithms","required_roles","separation_requirements","quorum","revocation","trust_boundary","candidate_trust_roots","authority"},"trust policy")
 if policy["schema"]!="worldmodel.external-evidence-trust-policy.v1" or policy["round643_seal_identity"]!=ROUND643_SEAL or not isinstance(policy["policy_id"],str) or not policy["policy_id"] or not isinstance(policy["policy_owner"],str) or not policy["policy_owner"]:raise TrustPolicyError("trust policy identity differs")
 if when(policy["expires_at_utc"])<=when(policy["issued_at_utc"]):raise TrustPolicyError("trust policy interval differs")
 if policy["accepted_algorithms"]!=ALGORITHMS or policy["required_roles"]!=ROLES or policy["separation_requirements"]!=SEPARATION or policy["quorum"]!=QUORUM or policy["revocation"]!=REVOCATION or policy["trust_boundary"]!=BOUNDARY or policy["authority"]!=AUTHORITY:raise TrustPolicyError("trust policy controls differ")
 roots=policy["candidate_trust_roots"]
 if not isinstance(roots,list) or len(roots)<2:raise TrustPolicyError("candidate trust-root quorum differs")
 owners=[];keys=[]
 for root in roots:
  exact(root,{"key_id","owner","public_key_base64","fingerprint_sha256","source","production_trusted"},"candidate trust root")
  if not root["key_id"] or not root["owner"] or root["owner"]==policy["policy_owner"] or root["source"]!="repository_fixture" or root["production_trusted"] is not False:raise TrustPolicyError("candidate trust-root boundary differs")
  try:key=base64.b64decode(root["public_key_base64"],validate=True)
  except Exception as exc:raise TrustPolicyError("candidate trust-root key differs") from exc
  if len(key)!=32 or root["fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise TrustPolicyError("candidate trust-root fingerprint differs")
  owners.append(root["owner"]);keys.append(root["key_id"])
 if len(set(owners))<2 or len(keys)!=len(set(keys)):raise TrustPolicyError("candidate trust-root independence differs")
 out={"schema":"worldmodel.external-evidence-trust-policy-receipt.v1","status":"external_trust_policy_ready_unanchored","round643_seal_identity":ROUND643_SEAL,"policy_id":policy["policy_id"],"policy_owner":policy["policy_owner"],"accepted_algorithms":ALGORITHMS,"required_roles":ROLES,"separation_requirements":SEPARATION,"quorum":QUORUM,"revocation":REVOCATION,"trust_boundary":BOUNDARY,"candidate_root_count":len(roots),"distinct_candidate_root_owners":len(set(owners)),"candidate_root_fingerprints":[root["fingerprint_sha256"] for root in roots],"external_root_signatures_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"authentic_external_evidence_accepted":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["trust_policy_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
