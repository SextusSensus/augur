"""No-code preflight kit for unresolved physical evaluation authority blockers."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
from typing import Any,Mapping
from .authority_certificate import inspect as inspect_authority
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha
BLOCKERS=("trust_anchor_governance_verified","physical_source_kind","physical_trials_attested","physical_cluster_independence_verified")
EXPECTED_SCHEMAS={"trust_anchor_governance_verified":"worldmodel-production-trust-governance-evidence/1.0","physical_source_kind":"worldmodel-physical-source-evidence/1.0","physical_trials_attested":"worldmodel-physical-trial-attestation-evidence/1.0","physical_cluster_independence_verified":"worldmodel-physical-cluster-independence-evidence/1.0"}
REQUIREMENTS={
 "trust_anchor_governance_verified":{"required":["production external governance organization distinct from data producer","out-of-band root pin","independent custody audit","revocation registry"],"forbidden":["deterministic test root","self-signed policy","data-producer-controlled trust anchor"]},
 "physical_source_kind":{"required":["physical_robot source kind","hardware identity","raw sensor-log package","calibration and clock lineage"],"forbidden":["analytical fixture","simulator-only records","renamed synthetic data"]},
 "physical_trials_attested":{"required":["attested physical execution","independent auditor and facility signatures","exact provenance binding"],"forbidden":["analytical-source attestation","self-attestation","unsigned trial claims"]},
 "physical_cluster_independence_verified":{"required":["independent reset protocol","randomization or separation design","external dependence review","trial-level evidence binding"],"forbidden":["unique IDs alone","row-level independence assumption","analytical group labels"]}}
def _load(path,label):
 try:return json.loads(Path(path).read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _authority(directory):
 inspected=inspect_authority(directory)
 if inspected["blockers"]!=list(BLOCKERS)or inspected["decision"]["physical_evaluation_authority_granted"]is not False:raise ContractValidationError("onboarding requires the exact denied four-blocker authority certificate")
 return inspected
def scaffold(authority_dir:Path,output:Path):
 authority_dir=authority_dir.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("onboarding scaffold output exists; overwrite disabled")
 authority=_authority(authority_dir);requirements={"schema_version":"worldmodel-physical-onboarding-requirements/1.0","authority_certificate_id":authority["certificate_id"],"authority_certificate_sha256":sha(authority_dir/"authority_certificate.json"),"blockers":{name:{"expected_schema":EXPECTED_SCHEMAS[name],**REQUIREMENTS[name]}for name in BLOCKERS},"status":{"templates_only":True,"authority_unchanged":True,"grant_capable":False}}
 output.mkdir(parents=True);(output/"templates").mkdir();(output/"requirements.json").write_bytes(canonical(requirements))
 for name in BLOCKERS:(output/"templates"/f"{name}.json").write_bytes(canonical({"schema_version":EXPECTED_SCHEMAS[name],"blocker":name,"replace_all_REQUIRED_values":"REQUIRED"}))
 (output/"submission_manifest.template.json").write_bytes(canonical({"schema_version":"worldmodel-physical-onboarding-submission/1.0","authority_certificate_id":authority["certificate_id"],"evidence":{name:{"path":f"{name}.json","sha256":"REQUIRED"}for name in BLOCKERS}}));files={str(p.relative_to(output)).replace("\\","/"):sha(p)for p in output.rglob("*")if p.is_file()};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-onboarding-scaffold-manifest/1.0","files":files}));return{"authority_certificate_id":authority["certificate_id"],"output":str(output),"blockers":list(BLOCKERS),"templates":4,"status":requirements["status"]}
def _evidence_path(root,item,label):
 if not isinstance(item,Mapping)or set(item)!={"path","sha256"}or not isinstance(item["path"],str):raise ContractValidationError(f"{label} evidence identity differs")
 relative=Path(item["path"])
 if relative.is_absolute():raise ContractValidationError(f"{label} evidence path must be relative")
 path=(root/relative).resolve()
 if path==root or root not in path.parents:raise ContractValidationError(f"{label} evidence escapes submission directory")
 if not path.is_file()or sha(path)!=item["sha256"]:raise ContractValidationError(f"{label} evidence integrity failure")
 return path
def _assess(name,value):
 if not isinstance(value,Mapping)or value.get("schema_version")!=EXPECTED_SCHEMAS[name]or value.get("blocker")!=name:return{"preflight_acceptable":False,"reason":"schema or blocker identity differs"}
 if name=="trust_anchor_governance_verified":ok=value.get("governance_kind")=="production_external"and value.get("self_signed")is False and value.get("governance_org_id")and value.get("data_producer_id")and value["governance_org_id"]!=value["data_producer_id"]and all(isinstance(value.get(k),str)and len(value[k])==64 for k in("root_pin_sha256","custody_audit_sha256","revocation_registry_sha256"));reason="requires production external non-self-signed governance, distinct organization, root pin, custody audit, and revocation registry"
 elif name=="physical_source_kind":ok=value.get("source_kind")=="physical_robot"and all(isinstance(value.get(k),str)and len(value[k])==64 for k in("hardware_identity_sha256","raw_log_package_sha256","calibration_sha256","clock_evidence_sha256"));reason="requires physical_robot source and bound hardware/raw/calibration/clock evidence"
 elif name=="physical_trials_attested":ok=value.get("physical_trials_attested")is True and value.get("external_role_attestation_verified")is True and value.get("source_kind")=="physical_robot"and isinstance(value.get("attestation_package_sha256"),str)and len(value["attestation_package_sha256"])==64;reason="requires externally role-attested physical trials bound to a physical source"
 else:ok=value.get("verification_method")=="external_trial_level_dependence_review"and value.get("reset_protocol_verified")is True and value.get("separation_design_verified")is True and value.get("external_reviewer_distinct")is True and isinstance(value.get("review_package_sha256"),str)and len(value["review_package_sha256"])==64;reason="requires external trial-level reset and dependence review; identifiers alone are insufficient"
 return{"preflight_acceptable":bool(ok),"reason":"preflight requirements satisfied; external verifier still required"if ok else reason}
def _audit_core(authority_dir:Path,submission_dir:Path):
 authority=_authority(authority_dir);manifest=_load(submission_dir/"submission_manifest.json","onboarding submission manifest")
 if not isinstance(manifest,Mapping)or set(manifest)!={"schema_version","authority_certificate_id","evidence"}or manifest.get("schema_version")!="worldmodel-physical-onboarding-submission/1.0"or manifest.get("authority_certificate_id")!=authority["certificate_id"]or set(manifest.get("evidence",{}))!=set(BLOCKERS):raise ContractValidationError("onboarding submission contract differs")
 assessments={};paths={}
 for name in BLOCKERS:
  path=_evidence_path(submission_dir,manifest["evidence"][name],name);paths[name]=path;assessments[name]=_assess(name,_load(path,f"{name} evidence"))
 acceptable=sum(v["preflight_acceptable"]for v in assessments.values());return authority,manifest,assessments,paths,acceptable
def audit(authority_dir:Path,submission_dir:Path,output:Path):
 authority_dir=authority_dir.resolve();submission_dir=submission_dir.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("onboarding audit output exists; overwrite disabled")
 authority,manifest,assessments,paths,acceptable=_audit_core(authority_dir,submission_dir);report={"schema_version":"worldmodel-physical-onboarding-audit/1.0","authority_certificate_id":authority["certificate_id"],"authority_certificate_sha256":sha(authority_dir/"authority_certificate.json"),"assessments":assessments,"summary":{"submitted":4,"preflight_acceptable":acceptable,"rejected":4-acceptable,"external_verification_required":4},"authority_decision":authority["decision"],"status":{"preflight_only":True,"authority_unchanged":True,"grant_capable":False,"physical_evaluation_authority_granted":False,"hardware_approved":False}}
 report["audit_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];output.mkdir(parents=True);shutil.copytree(authority_dir,output/"authority");(output/"submission").mkdir();shutil.copyfile(submission_dir/"submission_manifest.json",output/"submission"/"submission_manifest.json")
 for name,path in paths.items():shutil.copyfile(path,output/"submission"/path.name)
 (output/"onboarding_audit.json").write_bytes(canonical(report));files={str(p.relative_to(output)).replace("\\","/"):sha(p)for p in output.rglob("*")if p.is_file()};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-physical-onboarding-audit-manifest/1.0","files":files}));return{"audit_id":report["audit_id"],"output":str(output),"summary":report["summary"],"status":report["status"]}
def inspect(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","onboarding audit manifest");files=manifest.get("files",{})
 if not isinstance(files,Mapping)or"onboarding_audit.json"not in files or any(not(directory/name).is_file()or sha(directory/name)!=digest for name,digest in files.items()):raise ContractValidationError("onboarding audit package integrity failure")
 stored=_load(directory/"onboarding_audit.json","onboarding audit");authority,_,assessments,_,acceptable=_audit_core(directory/"authority",directory/"submission");base={"schema_version":"worldmodel-physical-onboarding-audit/1.0","authority_certificate_id":authority["certificate_id"],"authority_certificate_sha256":sha(directory/"authority"/"authority_certificate.json"),"assessments":assessments,"summary":{"submitted":4,"preflight_acceptable":acceptable,"rejected":4-acceptable,"external_verification_required":4},"authority_decision":authority["decision"],"status":{"preflight_only":True,"authority_unchanged":True,"grant_capable":False,"physical_evaluation_authority_granted":False,"hardware_approved":False}};base["audit_id"]=hashlib.sha256(canonical(base)).hexdigest()[:16]
 if stored!=base:raise ContractValidationError("onboarding audit differs from verified submissions")
 return{"audit_id":stored["audit_id"],"summary":stored["summary"],"status":stored["status"],"artifacts_verified":len(files)}
__all__=["audit","inspect","scaffold"]
