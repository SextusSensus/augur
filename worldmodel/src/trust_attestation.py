"""Ed25519 trust-root and dual-role attestation for provenance packages."""
from __future__ import annotations
import base64,hashlib,json,shutil
from datetime import datetime
from pathlib import Path
from typing import Any,Mapping
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha
from .trial_provenance import inspect_provenance
REQUIRED_ROLES=("independent_auditor","facility_quality_officer");CLAIMS=["artifact_integrity_reviewed","structural_provenance_reviewed"]
def _load(path:Path,label:str):
 try:return json.loads(path.read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _time(value):
 if not isinstance(value,str)or not value.endswith("Z"):raise ContractValidationError("attestation time must be UTC Z")
 try:return datetime.fromisoformat(value[:-1]+"+00:00")
 except ValueError as exc:raise ContractValidationError("attestation time is invalid")from exc
def _bytes(value,label):
 try:return base64.b64decode(value,validate=True)
 except(ValueError,TypeError)as exc:raise ContractValidationError(f"{label} base64 is invalid")from exc
def _verify(public_b64,signature_b64,message,label):
 try:Ed25519PublicKey.from_public_bytes(_bytes(public_b64,label+" public key")).verify(_bytes(signature_b64,label+" signature"),message)
 except(ValueError,InvalidSignature)as exc:raise ContractValidationError(f"{label} signature verification failed")from exc
def verify_attestation(provenance_dir:Path,trust_root_path:Path,pinned_root_sha256:str,policy_path:Path,policy_signature_path:Path,attestations_path:Path,evaluation_time:str,output:Path):
 provenance_dir=provenance_dir.resolve();trust_root_path=trust_root_path.resolve();policy_path=policy_path.resolve();policy_signature_path=policy_signature_path.resolve();attestations_path=attestations_path.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("attestation output exists; overwrite disabled")
 if not isinstance(pinned_root_sha256,str)or len(pinned_root_sha256)!=64 or sha(trust_root_path)!=pinned_root_sha256:raise ContractValidationError("trust root does not match out-of-band pin")
 provenance=inspect_provenance(provenance_dir);payload=_load(provenance_dir/"provenance.json","provenance package");root=_load(trust_root_path,"trust root");policy=_load(policy_path,"signer policy");policy_sig=_load(policy_signature_path,"policy signature");attestations=_load(attestations_path,"attestations");now=_time(evaluation_time)
 if not isinstance(root,Mapping)or set(root)!={"schema_version","trust_domain","key_id","algorithm","public_key_b64"}or root.get("schema_version")!="worldmodel-ed25519-trust-root/1.0"or root.get("algorithm")!="Ed25519":raise ContractValidationError("trust root contract differs")
 public=_bytes(root["public_key_b64"],"trust root public key")
 if root["key_id"]!="root-"+hashlib.sha256(public).hexdigest()[:16]:raise ContractValidationError("trust root key identity mismatch")
 if not isinstance(policy,Mapping)or set(policy)!={"schema_version","policy_id","trust_domain","valid_from","valid_until","required_roles","keys"}or policy.get("schema_version")!="worldmodel-attestation-signer-policy/1.0"or policy.get("trust_domain")!=root["trust_domain"]or policy.get("required_roles")!=list(REQUIRED_ROLES):raise ContractValidationError("signer policy contract differs")
 if not isinstance(policy_sig,Mapping)or set(policy_sig)!={"root_key_id","policy_sha256","signature_b64"}or policy_sig["root_key_id"]!=root["key_id"]or policy_sig["policy_sha256"]!=sha(policy_path):raise ContractValidationError("policy signature lineage mismatch")
 _verify(root["public_key_b64"],policy_sig["signature_b64"],canonical(policy),"trust-root policy")
 if not _time(policy["valid_from"])<=now<=_time(policy["valid_until"]):raise ContractValidationError("signer policy is outside validity window")
 keys={}
 for key in policy["keys"]:
  if not isinstance(key,Mapping)or set(key)!={"key_id","role","entity_id","algorithm","public_key_b64","valid_from","valid_until","revoked_at"}or key["algorithm"]!="Ed25519"or key["key_id"]in keys:raise ContractValidationError("signer key contract differs")
  raw=_bytes(key["public_key_b64"],"signer public key")
  if key["key_id"]!="signer-"+hashlib.sha256(raw).hexdigest()[:16]:raise ContractValidationError("signer key identity mismatch")
  keys[key["key_id"]]=key
 if not isinstance(attestations,list)or len(attestations)!=len(REQUIRED_ROLES):raise ContractValidationError("exactly two required role attestations are required")
 verified={};entities=set();signer_ids=set()
 provenance_sha=sha(provenance_dir/"provenance.json")
 for item in attestations:
  if not isinstance(item,Mapping)or set(item)!={"statement","signature_b64"}:raise ContractValidationError("attestation envelope differs")
  statement=item["statement"];expected_fields={"schema_version","trust_domain","provenance_id","provenance_sha256","source_kind","claims","signer_key_id","signer_role","signer_entity_id","issued_at","expires_at"}
  if not isinstance(statement,Mapping)or set(statement)!=expected_fields or statement.get("schema_version")!="worldmodel-provenance-attestation/1.0"or statement.get("trust_domain")!=root["trust_domain"]or statement.get("provenance_id")!=provenance["provenance_id"]or statement.get("provenance_sha256")!=provenance_sha or statement.get("source_kind")!=provenance["collection"]["source_kind"]or statement.get("claims")!=CLAIMS:raise ContractValidationError("attestation statement lineage or claims differ")
  key=keys.get(statement["signer_key_id"])
  if key is None or statement["signer_role"]!=key["role"]or statement["signer_entity_id"]!=key["entity_id"]:raise ContractValidationError("attestation signer authorization mismatch")
  issued=_time(statement["issued_at"]);expires=_time(statement["expires_at"])
  if not _time(key["valid_from"])<=issued<=now<=expires<=_time(key["valid_until"]):raise ContractValidationError("attestation or signer key is outside validity window")
  if key["revoked_at"]is not None and _time(key["revoked_at"])<=now:raise ContractValidationError("attestation signer key is revoked")
  if key["role"]not in REQUIRED_ROLES or key["role"]in verified or key["entity_id"]in entities or key["key_id"]in signer_ids:raise ContractValidationError("required signer roles and entities must be distinct")
  _verify(key["public_key_b64"],item["signature_b64"],canonical(statement),f"{key['role']} attestation");verified[key["role"]]=statement;entities.add(key["entity_id"]);signer_ids.add(key["key_id"])
 if set(verified)!=set(REQUIRED_ROLES):raise ContractValidationError("required signer roles are incomplete")
 status={"cryptographic_chain_verified":True,"required_signer_roles_verified":True,"external_role_attestation_verified":True,"trust_anchor_governance_verified":False,"physical_trials_attested":payload["collection"]["source_kind"]=="physical_robot","physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False}
 report={"schema_version":"worldmodel-trust-attestation-report/1.0","provenance_id":provenance["provenance_id"],"provenance_sha256":provenance_sha,"trust_root":{"trust_domain":root["trust_domain"],"key_id":root["key_id"],"sha256":sha(trust_root_path)},"policy":{"policy_id":policy["policy_id"],"sha256":sha(policy_path),"required_roles":list(REQUIRED_ROLES)},"evaluation_time":evaluation_time,"verified_attestations":{role:{"signer_key_id":verified[role]["signer_key_id"],"signer_entity_id":verified[role]["signer_entity_id"],"issued_at":verified[role]["issued_at"],"expires_at":verified[role]["expires_at"]}for role in REQUIRED_ROLES},"status":status};report["attestation_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16]
 output.mkdir(parents=True);shutil.copytree(provenance_dir,output/"provenance");inputs=output/"trust_inputs";inputs.mkdir();shutil.copyfile(trust_root_path,inputs/"trust_root.json");shutil.copyfile(policy_path,inputs/"signer_policy.json");shutil.copyfile(policy_signature_path,inputs/"policy_signature.json");shutil.copyfile(attestations_path,inputs/"attestations.json");(output/"attestation_report.json").write_bytes(canonical(report));files={str(p.relative_to(output)).replace("\\","/"):sha(p)for p in output.rglob("*")if p.is_file()};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-trust-attestation-artifact-manifest/1.0","files":files}));return{"attestation_id":report["attestation_id"],"output":str(output),"verified_roles":list(REQUIRED_ROLES),"status":status}
def inspect_attestation(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","attestation artifact manifest");files=manifest.get("files",{})
 if not isinstance(files,Mapping)or"attestation_report.json"not in files or any(not(directory/name).is_file()or sha(directory/name)!=digest for name,digest in files.items()):raise ContractValidationError("attestation package integrity failure")
 provenance=inspect_provenance(directory/"provenance");report=_load(directory/"attestation_report.json","attestation report");identity=report.get("attestation_id")
 if identity!=hashlib.sha256(canonical({k:v for k,v in report.items()if k!="attestation_id"})).hexdigest()[:16]or report.get("provenance_id")!=provenance["provenance_id"]or report.get("provenance_sha256")!=sha(directory/"provenance"/"provenance.json"):raise ContractValidationError("attestation report identity or provenance binding mismatch")
 expected={"cryptographic_chain_verified":True,"required_signer_roles_verified":True,"external_role_attestation_verified":True,"trust_anchor_governance_verified":False,"physical_trials_attested":provenance["collection"]["source_kind"]=="physical_robot","physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False}
 if report.get("status")!=expected:raise ContractValidationError("attestation authority boundary differs")
 return{"attestation_id":identity,"provenance_id":provenance["provenance_id"],"verified_roles":list(report["policy"]["required_roles"]),"status":report["status"],"artifacts_verified":len(files)}
__all__=["inspect_attestation","verify_attestation"]
