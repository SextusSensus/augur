"""Round 204 dual-control trust-root rotation Gauntlet."""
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
from src.root_rotation import rotate_root
from src.sealed_evaluation import canonical
from src.trust_governance import resolve_trust_registry


def private(label): return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def public(key): return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def main():
    old_private, new_private = private("r204-old-root"), private("r204-new-root")
    old_root = {"schema_version": "worldmodel-ed25519-trust-root/1.0", "root_id": "fixture-root-204-e1", "key_id": "fixture-root-key-204-e1", "public_key_hex": public(old_private)}
    new_root = {"schema_version": "worldmodel-ed25519-trust-root/1.0", "root_id": "fixture-root-204-e2", "key_id": "fixture-root-key-204-e2", "public_key_hex": public(new_private)}
    controllers = {f"recovery-{i}": private(f"r204-recovery-{i}") for i in range(3)}
    current = {"schema_version": "worldmodel-trust-state/1.0", "epoch": 1, "root": old_root, "recovery_registry": {name: public(key) for name, key in controllers.items()}}
    activates = 1786492800
    transition = {"schema_version": "worldmodel-root-transition/1.0", "previous_epoch": 1, "next_epoch": 2, "previous_state_hash": hashlib.sha256(canonical(current)).hexdigest(), "new_root": new_root, "activates_at": activates, "mode": "normal", "compromised_root_id": None}
    payload = canonical(transition)
    signatures = {"old_root_signature_hex": old_private.sign(payload).hex(), "recovery_signatures": {name: controllers[name].sign(payload).hex() for name in ("recovery-0", "recovery-1")}}
    rotated = rotate_root(current, transition, signatures, activates, 1)
    gates = []
    gates.append(("normal_rotation_requires_old_root_and_two_controllers", rotated["epoch"] == 2 and rotated["accepted_mode"] == "normal"))
    gates.append(("epoch_rollback_and_skip_refused", reject(lambda: rotate_root(current, {**transition, "next_epoch": 1}, signatures, activates, 1)) and reject(lambda: rotate_root(current, {**transition, "next_epoch": 3}, signatures, activates, 1))))
    gates.append(("predecessor_and_activation_refused", reject(lambda: rotate_root(current, {**transition, "previous_state_hash": "0" * 64}, signatures, activates, 1)) and reject(lambda: rotate_root(current, transition, signatures, activates - 1, 1))))
    unchanged = {**transition, "new_root": old_root}
    gates.append(("unchanged_root_refused", reject(lambda: rotate_root(current, unchanged, signatures, activates, 1))))
    one = {"old_root_signature_hex": signatures["old_root_signature_hex"], "recovery_signatures": {"recovery-0": signatures["recovery_signatures"]["recovery-0"]}}
    gates.append(("single_and_unknown_controller_refused", reject(lambda: rotate_root(current, transition, one, activates, 1)) and reject(lambda: rotate_root(current, transition, {"old_root_signature_hex": signatures["old_root_signature_hex"], "recovery_signatures": {"intruder": signatures["recovery_signatures"]["recovery-0"], "recovery-1": signatures["recovery_signatures"]["recovery-1"]}}, activates, 1))))
    no_old = copy.deepcopy(signatures); no_old["old_root_signature_hex"] = None
    forged = copy.deepcopy(signatures); forged["recovery_signatures"]["recovery-0"] = controllers["recovery-1"].sign(payload).hex()
    gates.append(("missing_old_root_and_forgery_refused", reject(lambda: rotate_root(current, transition, no_old, activates, 1)) and reject(lambda: rotate_root(current, transition, forged, activates, 1))))
    emergency = {**transition, "mode": "emergency", "compromised_root_id": old_root["root_id"]}
    epayload = canonical(emergency)
    emergency_signatures = {"old_root_signature_hex": None, "recovery_signatures": {name: key.sign(epayload).hex() for name, key in controllers.items()}}
    recovered = rotate_root(current, emergency, emergency_signatures, activates, 1)
    partial = copy.deepcopy(emergency_signatures); partial["recovery_signatures"].pop("recovery-2")
    gates.append(("emergency_requires_unanimous_independent_recovery", recovered["accepted_mode"] == "emergency" and reject(lambda: rotate_root(current, emergency, partial, activates, 1))))
    old_floor = copy.deepcopy(current); old_floor["epoch"] = 0
    gates.append(("stored_epoch_floor_refuses_old_state", reject(lambda: rotate_root(old_floor, transition, signatures, activates, 1))))

    registry203 = json.loads((ROOT / "data" / "round-202-external-result-trust-registry.json").read_text())
    certs, cert_sigs = [], {}
    for index, (entity, entry) in enumerate(sorted(registry203.items())):
        cert = {"schema_version": "worldmodel-ed25519-role-certificate/1.0", "serial": f"cert-204-{index}", "entity_id": entity, "role": entry["role"], "key_id": entry["key_id"], "public_key_hex": entry["public_key_hex"], "issuer_root_id": new_root["root_id"], "issuer_key_id": new_root["key_id"], "valid_from": activates - 1, "valid_until": activates + 86400}
        certs.append(cert); cert_sigs[cert["serial"]] = new_private.sign(canonical(cert)).hex()
    crl = {"schema_version": "worldmodel-ed25519-crl/1.0", "issuer_root_id": new_root["root_id"], "issuer_key_id": new_root["key_id"], "sequence": 1, "issued_at": activates - 1, "next_update": activates + 3600, "revoked": []}
    resolved = resolve_trust_registry(rotated["root"], certs, cert_sigs, crl, new_private.sign(canonical(crl)).hex(), activates, 1, {"entity_id": "rotation-resolution-team", "role": "independent_trust_registry_resolver"})
    gates.append(("rotated_root_composes_with_certificate_resolution", resolved["root_id"] == new_root["root_id"] and resolved["certificates_resolved"] == 4))
    gates.append(("rotation_and_resolution_are_nongranting", not rotated["authority"]["runtime_active"] and not recovered["authority"]["hardware_approved"] and not resolved["authority"]["command_executed"]))
    evidence = {"round": 204, "title": "Dual-control trust-root rotation and recovery", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "previous_epoch": 1, "accepted_epoch": rotated["epoch"], "normal_recovery_threshold": "2-of-3 plus old root", "emergency_recovery_threshold": "3-of-3 without old root", "certificates_resolved_under_new_root": resolved["certificates_resolved"], "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Consecutive hash-linked root rotation, normal dual control, unanimous emergency recovery, activation timing, rollback refusal, and composition with rooted certificate resolution.", "not_demonstrated": "Production key custody, recovery-operator independence, trusted time, real incident response, physical truth, model activation, or deployment authority."}}
    (ROOT / "data" / "round-204-root-transition.json").write_bytes(canonical({"current_state": current, "transition": transition, "signatures": signatures}))
    (ROOT / "data" / "round-204-rotated-trust-state.json").write_bytes(canonical(rotated))
    (ROOT / "data" / "round-204-dual-control-root-rotation.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
