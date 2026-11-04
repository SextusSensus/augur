"""Materialize a deterministic Ed25519 dual-role test trust chain."""
from __future__ import annotations
import base64,hashlib,json,sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round168_trial_provenance_fixture import materialize as materialize_provenance_inputs
from src.trial_provenance import create_provenance
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round169_trust_attestation";EVALUATION_TIME="2026-06-01T00:00:00Z"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def key(label):return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def pub(private):return private.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
def b64(value):return base64.b64encode(value).decode()
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();base=materialize_provenance_inputs(output/"provenance_source");provenance=output/"provenance_package";create_provenance(base["provenance_dataset_manifest"],base["provenance_test_artifact"],base["provenance_collection"],base["provenance_trials"],base["provenance_source_dir"],provenance);trust=output/"trust_inputs";trust.mkdir(parents=True,exist_ok=True);root_private=key("round169-root");root_public=pub(root_private);root={"schema_version":"worldmodel-ed25519-trust-root/1.0","trust_domain":"worldmodel-round169-test-domain","key_id":"root-"+hashlib.sha256(root_public).hexdigest()[:16],"algorithm":"Ed25519","public_key_b64":b64(root_public)};root_path=trust/"trust_root.json";root_path.write_bytes(canonical(root))
 signers=[];private_by_role={}
 for role,entity in(("independent_auditor","test-audit-organization"),("facility_quality_officer","test-facility-quality-office")):
  private=key("round169-"+role);raw=pub(private);private_by_role[role]=private;signers.append({"key_id":"signer-"+hashlib.sha256(raw).hexdigest()[:16],"role":role,"entity_id":entity,"algorithm":"Ed25519","public_key_b64":b64(raw),"valid_from":"2026-01-01T00:00:00Z","valid_until":"2027-01-01T00:00:00Z","revoked_at":None})
 policy={"schema_version":"worldmodel-attestation-signer-policy/1.0","policy_id":"round169-dual-role-test-policy","trust_domain":root["trust_domain"],"valid_from":"2026-01-01T00:00:00Z","valid_until":"2027-01-01T00:00:00Z","required_roles":["independent_auditor","facility_quality_officer"],"keys":signers};policy_path=trust/"signer_policy.json";policy_path.write_bytes(canonical(policy));policy_signature={"root_key_id":root["key_id"],"policy_sha256":sha(policy_path),"signature_b64":b64(root_private.sign(canonical(policy)))};policy_sig_path=trust/"policy_signature.json";policy_sig_path.write_bytes(canonical(policy_signature));provenance_payload=json.loads((provenance/"provenance.json").read_text());attestations=[]
 for signer in signers:
  statement={"schema_version":"worldmodel-provenance-attestation/1.0","trust_domain":root["trust_domain"],"provenance_id":provenance_payload["provenance_id"],"provenance_sha256":sha(provenance/"provenance.json"),"source_kind":provenance_payload["collection"]["source_kind"],"claims":["artifact_integrity_reviewed","structural_provenance_reviewed"],"signer_key_id":signer["key_id"],"signer_role":signer["role"],"signer_entity_id":signer["entity_id"],"issued_at":"2026-05-01T00:00:00Z","expires_at":"2026-12-01T00:00:00Z"};attestations.append({"statement":statement,"signature_b64":b64(private_by_role[signer["role"]].sign(canonical(statement)))})
 attestations_path=trust/"attestations.json";attestations_path.write_bytes(canonical(attestations));return{"provenance_package":provenance,"trust_root":root_path,"pinned_root_sha256":sha(root_path),"signer_policy":policy_path,"policy_signature":policy_sig_path,"attestations":attestations_path,"evaluation_time":EVALUATION_TIME}
if __name__=="__main__":print(json.dumps({k:str(v)for k,v in materialize().items()},indent=2,sort_keys=True))
