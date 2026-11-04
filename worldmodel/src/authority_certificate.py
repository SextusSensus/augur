"""Fail-closed composition of sealed evaluation, statistics, provenance, and trust."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .metric_evaluation import _opening,inspect_stratified
from .sealed_evaluation import canonical,inspect_reservation
from .streaming_coverage import sha
from .trust_attestation import inspect_attestation

REQUIRED=("sealed_evaluation_integrity","candidate_submission_bound","bounded_error_contract_satisfied","synthetic_coverage_audit_passed","structural_provenance_complete","independent_signer_roles_verified","external_role_attestation_verified","trust_anchor_governance_verified","physical_source_kind","physical_trials_attested","physical_cluster_independence_verified")
def _load(path,label):
 try:return json.loads(Path(path).read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _derive(reservation_dir:Path,opening_dir:Path,bounded_dir:Path,attestation_dir:Path):
 reservation=inspect_reservation(reservation_dir);_,opening=_opening(opening_dir);bounded=inspect_stratified(bounded_dir);attestation=inspect_attestation(attestation_dir);bounded_report=bounded["report"];bounded_lineage=_load(bounded_dir/"private_lineage.json","bounded evaluation private lineage");attestation_report=_load(attestation_dir/"attestation_report.json","trust attestation report");provenance=_load(attestation_dir/"provenance"/"provenance.json","attested provenance")
 if opening["reservation_id"]!=reservation["reservation_id"]or opening["test_artifact_sha256"]!=reservation["test_artifact"]["sha256"]:raise ContractValidationError("opening does not bind sealed reservation")
 if bounded_report.get("test_artifact_sha256")!=opening["test_artifact_sha256"]:raise ContractValidationError("bounded evaluation test lineage differs")
 if provenance.get("lineage",{}).get("test_artifact_sha256")!=opening["test_artifact_sha256"]:raise ContractValidationError("attested provenance test lineage differs")
 if bounded_lineage.get("report_id")!=bounded_report.get("report_id"):raise ContractValidationError("bounded candidate lineage differs")
 if attestation_report.get("provenance_id")!=provenance.get("provenance_id"):raise ContractValidationError("attestation provenance identity differs")
 bs=bounded_report["status"];ats=attestation_report["status"];ps=provenance["status"];source=provenance["collection"]["source_kind"]
 values={"sealed_evaluation_integrity":True,"candidate_submission_bound":True,"bounded_error_contract_satisfied":bounded_report.get("physical_error_bound_m")==.2 and bs.get("finite_sample_bound_valid_under_declared_assumptions")is True,"synthetic_coverage_audit_passed":bs.get("synthetic_coverage_audit_passed")is True,"structural_provenance_complete":ps.get("structural_provenance_complete")is True,"independent_signer_roles_verified":ats.get("required_signer_roles_verified")is True,"external_role_attestation_verified":ats.get("external_role_attestation_verified")is True,"trust_anchor_governance_verified":ats.get("trust_anchor_governance_verified")is True,"physical_source_kind":source=="physical_robot","physical_trials_attested":ats.get("physical_trials_attested")is True,"physical_cluster_independence_verified":ats.get("physical_cluster_independence_verified")is True}
 premises={name:{"required":True,"observed":bool(values[name]),"satisfied":bool(values[name])}for name in REQUIRED};blockers=[name for name in REQUIRED if not values[name]];granted=not blockers
 certificate={"schema_version":"worldmodel-physical-evaluation-authority-certificate/1.0","lineage":{"reservation_id":reservation["reservation_id"],"opening_id":opening["opening_id"],"bounded_report_id":bounded_report["report_id"],"attestation_id":attestation["attestation_id"],"provenance_id":provenance["provenance_id"],"test_artifact_sha256":opening["test_artifact_sha256"],"submission_id":bounded_lineage["submission_id"],"candidate":bounded_lineage["candidate"]},"premises":premises,"blockers":blockers,"decision":{"physical_evaluation_authority_granted":granted,"bounded_statistical_result_available":True,"deployment_coverage_authority":granted,"training_authority":False,"simulation_eligible":False,"hardware_approved":False,"safety_approved":False}};certificate["certificate_id"]=hashlib.sha256(canonical(certificate)).hexdigest()[:16];return certificate
def compose(reservation_dir:Path,opening_dir:Path,bounded_dir:Path,attestation_dir:Path,output:Path):
 reservation_dir=reservation_dir.resolve();opening_dir=opening_dir.resolve();bounded_dir=bounded_dir.resolve();attestation_dir=attestation_dir.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("authority certificate output exists; overwrite disabled")
 certificate=_derive(reservation_dir,opening_dir,bounded_dir,attestation_dir);output.mkdir(parents=True)
 for name,source in(("reservation",reservation_dir),("opening",opening_dir),("bounded_evaluation",bounded_dir),("attestation",attestation_dir)):shutil.copytree(source,output/name)
 (output/"authority_certificate.json").write_bytes(canonical(certificate));files={str(p.relative_to(output)).replace("\\","/"):sha(p)for p in output.rglob("*")if p.is_file()};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-authority-certificate-artifact-manifest/1.0","files":files}));return{"certificate_id":certificate["certificate_id"],"output":str(output),"blockers":certificate["blockers"],"decision":certificate["decision"]}
def inspect(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","authority artifact manifest");files=manifest.get("files",{})
 if not isinstance(files,Mapping)or"authority_certificate.json"not in files or any(not(directory/name).is_file()or sha(directory/name)!=digest for name,digest in files.items()):raise ContractValidationError("authority certificate package integrity failure")
 stored=_load(directory/"authority_certificate.json","authority certificate");derived=_derive(directory/"reservation",directory/"opening",directory/"bounded_evaluation",directory/"attestation")
 if stored!=derived:raise ContractValidationError("authority certificate differs from verified premises")
 return{"certificate_id":stored["certificate_id"],"lineage":stored["lineage"],"blockers":stored["blockers"],"decision":stored["decision"],"artifacts_verified":len(files)}
__all__=["compose","inspect"]
