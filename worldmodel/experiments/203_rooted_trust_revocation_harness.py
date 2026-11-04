"""Round 203 trust-root, certificate-validity, and CRL Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
from src.signed_result_ingestion import verify_result
from src.trust_governance import resolve_trust_registry


def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError): return True


def main():
    package = json.loads((ROOT / "data" / "round-201-experimental-training-package.json").read_text())
    authorization = json.loads((ROOT / "data" / "round-201-experimental-training-authorization.json").read_text())
    dry = json.loads((ROOT / "data" / "round-201-experimental-training-dry-run.json").read_text())
    old_registry = json.loads((ROOT / "data" / "round-202-external-result-trust-registry.json").read_text())
    signed = json.loads((ROOT / "data" / "round-202-signed-external-result-manifest.json").read_text())
    bundle = json.loads((ROOT / "data" / "round-202-external-result-artifacts.json").read_text())
    payloads = {role: canonical(value) for role, value in bundle.items()}
    root_private = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"round-203-fixture-root").digest())
    root = {"schema_version": "worldmodel-ed25519-trust-root/1.0", "root_id": "fixture-root-203", "key_id": "fixture-root-key-1", "public_key_hex": root_private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()}
    now = 1786406400
    certificates = []
    signatures = {}
    for index, (entity, entry) in enumerate(sorted(old_registry.items())):
        certificate = {"schema_version": "worldmodel-ed25519-role-certificate/1.0", "serial": f"cert-203-{index}", "entity_id": entity, "role": entry["role"], "key_id": entry["key_id"], "public_key_hex": entry["public_key_hex"], "issuer_root_id": root["root_id"], "issuer_key_id": root["key_id"], "valid_from": now - 86400, "valid_until": now + 86400}
        certificates.append(certificate); signatures[certificate["serial"]] = root_private.sign(canonical(certificate)).hex()
    crl = {"schema_version": "worldmodel-ed25519-crl/1.0", "issuer_root_id": root["root_id"], "issuer_key_id": root["key_id"], "sequence": 7, "issued_at": now - 3600, "next_update": now + 3600, "revoked": []}
    crl_signature = root_private.sign(canonical(crl)).hex()
    resolver = {"entity_id": "trust-resolution-team", "role": "independent_trust_registry_resolver"}
    resolved = resolve_trust_registry(root, certificates, signatures, crl, crl_signature, now, 7, resolver)
    verified = verify_result(package, authorization, dry, signed["manifest"], signed["operator_signature_hex"], resolved["registry"], payloads, set(), {"entity_id": "result-verification-team", "role": "independent_external_result_verifier"})
    gates = []
    gates.append(("pinned_root_resolves_all_signers", resolved["root_id"] == root["root_id"] and resolved["certificates_resolved"] == 4))
    gates.append(("certificate_validity_and_unique_roles", all(item["valid_at_evaluation"] and not item["revoked"] for item in resolved["certificate_audit"]) and len(resolved["registry"]) == 4))
    gates.append(("fresh_monotone_crl", resolved["crl_sequence"] == 7 and resolved["evaluation_time"] == now))
    gates.append(("resolved_registry_composes_with_signed_ingestion", verified["status"] == "quarantined_verified_result" and verified["audits_verified"] == 3))
    revoked_crl = copy.deepcopy(crl); revoked_crl["sequence"] = 8; revoked_crl["revoked"] = [{"serial": certificates[0]["serial"], "reason": "key_compromise", "revoked_at": now - 10}]
    gates.append(("revoked_certificate_refused", reject(lambda: resolve_trust_registry(root, certificates, signatures, revoked_crl, root_private.sign(canonical(revoked_crl)).hex(), now, 7, resolver))))
    expired = copy.deepcopy(certificates); expired[0]["valid_until"] = now
    expired_signatures = dict(signatures); expired_signatures[expired[0]["serial"]] = root_private.sign(canonical(expired[0])).hex()
    future = copy.deepcopy(certificates); future[0]["valid_from"] = now + 1
    future_signatures = dict(signatures); future_signatures[future[0]["serial"]] = root_private.sign(canonical(future[0])).hex()
    gates.append(("expired_and_not_yet_valid_certificates_refused", reject(lambda: resolve_trust_registry(root, expired, expired_signatures, crl, crl_signature, now, 7, resolver)) and reject(lambda: resolve_trust_registry(root, future, future_signatures, crl, crl_signature, now, 7, resolver))))
    forged = copy.deepcopy(certificates); forged[0]["role"] = "independent_rollback_auditor"
    gates.append(("forged_certificate_refused", reject(lambda: resolve_trust_registry(root, forged, signatures, crl, crl_signature, now, 7, resolver))))
    stale = copy.deepcopy(crl); stale["next_update"] = now
    rollback = copy.deepcopy(crl); rollback["sequence"] = 6
    gates.append(("stale_and_rollback_crl_refused", reject(lambda: resolve_trust_registry(root, certificates, signatures, stale, root_private.sign(canonical(stale)).hex(), now, 7, resolver)) and reject(lambda: resolve_trust_registry(root, certificates, signatures, rollback, root_private.sign(canonical(rollback)).hex(), now, 7, resolver))))
    wrong_root = dict(root); wrong_key = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"wrong-root").digest()); wrong_root["public_key_hex"] = wrong_key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    gates.append(("wrong_trust_root_refused", reject(lambda: resolve_trust_registry(wrong_root, certificates, signatures, crl, crl_signature, now, 7, resolver))))
    gates.append(("trust_resolution_is_nongranting", not resolved["authority"]["runtime_active"] and not resolved["authority"]["hardware_approved"] and not verified["runtime_active"] and not verified["checkpoint_loaded"]))
    evidence = {"round": 203, "title": "Rooted trust, expiration, and revocation", "result": "PASS" if all(value for _, value in gates) else "FAIL", "gates": [{"name": name, "pass": value} for name, value in gates], "summary": {"gates_passed": sum(value for _, value in gates), "gates_total": len(gates), "signature_algorithm": "Ed25519", "root_id": root["root_id"], "certificates_resolved": resolved["certificates_resolved"], "crl_sequence": resolved["crl_sequence"], "revoked_certificates_accepted": 0, "expired_certificates_accepted": 0, "verified_result_status": verified["status"], "checkpoint_loaded": False, "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Pinned-root Ed25519 certificate verification, exact time validity, signed fresh CRL, revocation, sequence rollback refusal, and composition with signed result ingestion.", "not_demonstrated": "Production root custody, real organizational identity proofing, secure time source, online revocation distribution, physical truth, checkpoint activation, or deployment authority."}}
    (ROOT / "data" / "round-203-fixture-trust-root.json").write_bytes(canonical(root))
    (ROOT / "data" / "round-203-role-certificates.json").write_bytes(canonical({"certificates": certificates, "signatures": signatures}))
    (ROOT / "data" / "round-203-certificate-revocation-list.json").write_bytes(canonical({"crl": crl, "signature_hex": crl_signature}))
    (ROOT / "data" / "round-203-resolved-trust-registry.json").write_bytes(canonical(resolved))
    (ROOT / "data" / "round-203-rooted-trust-revocation.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
