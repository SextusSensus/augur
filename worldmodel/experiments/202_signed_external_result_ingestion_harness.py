"""Round 202 signed external-result ingestion Gauntlet."""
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
from src.signed_result_ingestion import AUDITS, load_checkpoint, verify_result


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def key(entity):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(("round-202:" + entity).encode()).digest())


def run_id(manifest):
    return hashlib.sha256(canonical({name: value for name, value in manifest.items() if name != "run_id"})).hexdigest()[:16]


def main():
    package = json.loads((ROOT / "data" / "round-201-experimental-training-package.json").read_text())
    authorization = json.loads((ROOT / "data" / "round-201-experimental-training-authorization.json").read_text())
    dry = json.loads((ROOT / "data" / "round-201-experimental-training-dry-run.json").read_text())
    entities = {
        "external-operator": "experimental_training_operator",
        "audit-integration": "independent_sealed_integration_auditor",
        "audit-interface": "independent_interface_forgetting_auditor",
        "audit-rollback": "independent_rollback_auditor",
    }
    private = {entity: key(entity) for entity in entities}
    registry = {
        entity: {"role": role, "key_id": f"ed25519-{entity}", "public_key_hex": private[entity].public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()}
        for entity, role in entities.items()
    }
    payloads = {}
    for seed in package["recipe"]["content"]["random_seeds"]:
        payloads[f"checkpoint_seed_{seed}"] = canonical({"schema_version": "worldmodel-safe-json-checkpoint/1.0", "package_id": package["package_id"], "seed": seed, "state_dict": {"gain": 0.1 + seed / 10000, "bias": -0.01}})
        payloads[f"metrics_seed_{seed}"] = canonical({"schema_version": "worldmodel-external-training-metrics/1.0", "package_id": package["package_id"], "seed": seed, "epochs_completed": 50, "final_training_loss": 0.012 + seed / 100000})
    audit_entities = {"sealed_novelty_integration": "audit-integration", "interface_catastrophic_forgetting": "audit-interface", "rollback_qualification": "audit-rollback"}
    audit_signatures = {}
    for audit_name, entity in audit_entities.items():
        payload = canonical({"schema_version": "worldmodel-external-post-training-audit/1.0", "package_id": package["package_id"], "audit_name": audit_name, "accepted": True, "report_sha256": hashlib.sha256((audit_name + ":report").encode()).hexdigest()})
        payloads[f"audit_{audit_name}"] = payload
        audit_signatures[audit_name] = {"entity_id": entity, "key_id": registry[entity]["key_id"], "signature_hex": private[entity].sign(payload).hex()}
    descriptors = {role: {"sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)} for role, payload in payloads.items()}
    manifest = {"schema_version": "worldmodel-signed-external-training-result/1.0", "package_id": package["package_id"], "authorization_id": authorization["authorization_id"], "dry_run_id": dry["dry_run_id"], "operator": {"entity_id": "external-operator", "key_id": registry["external-operator"]["key_id"]}, "seeds": package["recipe"]["content"]["random_seeds"], "artifacts": descriptors, "audits": audit_signatures, "training": {"started": True, "completed": True, "network_used": False, "package_modified": False}, "run_id": ""}
    manifest["run_id"] = run_id(manifest)
    manifest_signature = private["external-operator"].sign(canonical(manifest)).hex()
    verifier = {"entity_id": "result-verification-team", "role": "independent_external_result_verifier"}
    result = verify_result(package, authorization, dry, manifest, manifest_signature, registry, payloads, set(), verifier)
    gates = []
    gates.append(("operator_manifest_ed25519_verified", result["operator_entity_id"] == "external-operator" and len(manifest_signature) == 128))
    gates.append(("three_independent_audit_signatures_verified", result["audits_verified"] == 3 and len(set(result["auditor_entity_ids"])) == 3))
    gates.append(("all_seeds_and_artifacts_complete", result["seeds_verified"] == 3 and result["artifacts_verified"] == 9))
    gates.append(("safe_json_checkpoints_not_loaded", result["status"] == "quarantined_verified_result" and not result["checkpoint_loaded"]))
    tampered_payloads = dict(payloads); tampered_payloads["checkpoint_seed_201"] += b" "
    tampered_manifest = copy.deepcopy(manifest); tampered_manifest["training"]["network_used"] = True; tampered_manifest["run_id"] = run_id(tampered_manifest)
    missing_payloads = dict(payloads); missing_payloads.pop("metrics_seed_203")
    gates.append(("payload_and_manifest_tampering_refused", reject(lambda: verify_result(package, authorization, dry, manifest, manifest_signature, registry, tampered_payloads, set(), verifier)) and reject(lambda: verify_result(package, authorization, dry, tampered_manifest, manifest_signature, registry, payloads, set(), verifier))))
    gates.append(("incomplete_seed_result_refused", reject(lambda: verify_result(package, authorization, dry, manifest, manifest_signature, registry, missing_payloads, set(), verifier))))
    wrong_audits = copy.deepcopy(manifest); wrong_audits["audits"]["rollback_qualification"]["entity_id"] = "audit-interface"; wrong_audits["audits"]["rollback_qualification"]["key_id"] = registry["audit-interface"]["key_id"]; wrong_audits["run_id"] = run_id(wrong_audits); wrong_signature = private["external-operator"].sign(canonical(wrong_audits)).hex()
    gates.append(("wrong_audit_role_refused", reject(lambda: verify_result(package, authorization, dry, wrong_audits, wrong_signature, registry, payloads, set(), verifier))))
    gates.append(("accepted_run_replay_refused", reject(lambda: verify_result(package, authorization, dry, manifest, manifest_signature, registry, payloads, {manifest["run_id"]}, verifier))))
    gates.append(("deterministic_content_bound_ingestion", result == verify_result(package, authorization, dry, manifest, manifest_signature, registry, payloads, set(), verifier)))
    gates.append(("verified_result_grants_no_runtime_authority", reject(lambda: load_checkpoint(result)) and not result["promoted"] and not result["runtime_active"] and not result["simulation_eligible"] and not result["hardware_approved"]))
    bundle = {role: json.loads(payload) for role, payload in sorted(payloads.items())}
    evidence = {"round": 202, "title": "Signed external result ingestion", "result": "PASS" if all(value for _, value in gates) else "FAIL", "gates": [{"name": name, "pass": value} for name, value in gates], "summary": {"gates_passed": sum(value for _, value in gates), "gates_total": len(gates), "signature_algorithm": "Ed25519", "operator_signatures": 1, "independent_audit_signatures": result["audits_verified"], "seeds_verified": result["seeds_verified"], "artifacts_verified": result["artifacts_verified"], "run_id": result["run_id"], "status": result["status"], "checkpoint_loaded": False, "promoted": False, "runtime_active": False, "command_executed": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Ed25519 operator and independent audit signature verification, complete content-bound seed artifacts, lineage, replay refusal, and quarantined safe-JSON result ingestion.", "not_demonstrated": "Truth of externally signed measurements, physical validity, checkpoint execution, model promotion, runtime activation, simulation eligibility, hardware approval, or deployment authority."}}
    (ROOT / "data" / "round-202-external-result-artifacts.json").write_bytes(canonical(bundle))
    (ROOT / "data" / "round-202-external-result-trust-registry.json").write_bytes(canonical(registry))
    (ROOT / "data" / "round-202-signed-external-result-manifest.json").write_bytes(canonical({"manifest": manifest, "operator_signature_hex": manifest_signature}))
    (ROOT / "data" / "round-202-verified-external-result.json").write_bytes(canonical(result))
    (ROOT / "data" / "round-202-signed-external-result-ingestion.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
