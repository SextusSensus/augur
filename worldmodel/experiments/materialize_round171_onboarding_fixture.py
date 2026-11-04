"""Materialize four realistic but unacceptable analytical blocker substitutes."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round170_authority_fixture import materialize as materialize_inputs
from src.authority_certificate import compose
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round171_physical_onboarding"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();inputs=materialize_inputs(output/"authority_source");authority=output/"authority_package";compose(inputs["reservation"],inputs["opening"],inputs["bounded_evaluation"],inputs["attestation"],authority);submission=output/"substitute_submission";submission.mkdir(parents=True,exist_ok=True);evidence={
 "trust_anchor_governance_verified":{"schema_version":"worldmodel-production-trust-governance-evidence/1.0","blocker":"trust_anchor_governance_verified","governance_kind":"deterministic_test_domain","self_signed":True,"governance_org_id":"fixture-producer","data_producer_id":"fixture-producer","root_pin_sha256":"0"*64,"custody_audit_sha256":"0"*64,"revocation_registry_sha256":"0"*64},
 "physical_source_kind":{"schema_version":"worldmodel-physical-source-evidence/1.0","blocker":"physical_source_kind","source_kind":"analytical_fixture","hardware_identity_sha256":"0"*64,"raw_log_package_sha256":"0"*64,"calibration_sha256":"0"*64,"clock_evidence_sha256":"0"*64},
 "physical_trials_attested":{"schema_version":"worldmodel-physical-trial-attestation-evidence/1.0","blocker":"physical_trials_attested","source_kind":"analytical_fixture","physical_trials_attested":False,"external_role_attestation_verified":True,"attestation_package_sha256":"0"*64},
 "physical_cluster_independence_verified":{"schema_version":"worldmodel-physical-cluster-independence-evidence/1.0","blocker":"physical_cluster_independence_verified","verification_method":"identifier_uniqueness_only","reset_protocol_verified":False,"separation_design_verified":False,"external_reviewer_distinct":False,"review_package_sha256":"0"*64}}
 refs={}
 for name,value in evidence.items():path=submission/f"{name}.json";path.write_bytes(canonical(value));refs[name]={"path":path.name,"sha256":sha(path)}
 certificate=json.loads((authority/"authority_certificate.json").read_text());manifest={"schema_version":"worldmodel-physical-onboarding-submission/1.0","authority_certificate_id":certificate["certificate_id"],"evidence":refs};(submission/"submission_manifest.json").write_bytes(canonical(manifest));return{"authority":authority,"submission":submission}
if __name__=="__main__":print(json.dumps({k:str(v)for k,v in materialize().items()},indent=2,sort_keys=True))
