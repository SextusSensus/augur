"""Monotone, dual-control Ed25519 trust-root transitions."""
from __future__ import annotations

import hashlib
from typing import Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _verify(key_hex: str, signature_hex: str, payload: bytes, label: str) -> None:
    if not _hex(key_hex, 64) or not _hex(signature_hex, 128):
        raise ContractValidationError(f"{label} signature encoding is invalid")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key_hex)).verify(bytes.fromhex(signature_hex), payload)
    except (InvalidSignature, ValueError) as exc:
        raise ContractValidationError(f"{label} signature verification failed") from exc


def rotate_root(current_state: Mapping, transition: Mapping, signatures: Mapping, evaluation_time: int, minimum_epoch: int) -> dict:
    state_fields = {"schema_version", "epoch", "root", "recovery_registry"}
    root_fields = {"schema_version", "root_id", "key_id", "public_key_hex"}
    transition_fields = {"schema_version", "previous_epoch", "next_epoch", "previous_state_hash", "new_root", "activates_at", "mode", "compromised_root_id"}
    accepted_state_fields = (state_fields, state_fields | {"transition_id", "accepted_mode", "authority"})
    if not isinstance(current_state, Mapping) or set(current_state) not in accepted_state_fields or current_state.get("schema_version") != "worldmodel-trust-state/1.0":
        raise ContractValidationError("current trust state differs")
    root = current_state["root"]
    registry = current_state["recovery_registry"]
    if not isinstance(root, Mapping) or set(root) != root_fields or not _hex(root.get("public_key_hex"), 64) or not isinstance(registry, Mapping) or len(registry) != 3:
        raise ContractValidationError("current root or recovery registry differs")
    if isinstance(current_state["epoch"], bool) or not isinstance(current_state["epoch"], int) or current_state["epoch"] < minimum_epoch:
        raise ContractValidationError("current trust epoch is rolled back")
    if any(not isinstance(k, str) or not k or not _hex(v, 64) for k, v in registry.items()) or len(set(registry.values())) != 3:
        raise ContractValidationError("recovery identities or keys differ")
    if not isinstance(transition, Mapping) or set(transition) != transition_fields or transition.get("schema_version") != "worldmodel-root-transition/1.0":
        raise ContractValidationError("root transition fields differ")
    if transition["previous_epoch"] != current_state["epoch"] or transition["next_epoch"] != current_state["epoch"] + 1:
        raise ContractValidationError("root transition epoch is nonconsecutive")
    expected_hash = hashlib.sha256(canonical(current_state)).hexdigest()
    if transition["previous_state_hash"] != expected_hash:
        raise ContractValidationError("root transition predecessor differs")
    if isinstance(evaluation_time, bool) or not isinstance(evaluation_time, int) or isinstance(transition["activates_at"], bool) or not isinstance(transition["activates_at"], int) or evaluation_time < transition["activates_at"]:
        raise ContractValidationError("root transition is not active")
    new_root = transition["new_root"]
    if not isinstance(new_root, Mapping) or set(new_root) != root_fields or new_root.get("schema_version") != "worldmodel-ed25519-trust-root/1.0" or not _hex(new_root.get("public_key_hex"), 64) or new_root["root_id"] == root["root_id"] or new_root["key_id"] == root["key_id"] or new_root["public_key_hex"] == root["public_key_hex"]:
        raise ContractValidationError("new root does not establish key continuity change")
    if not isinstance(signatures, Mapping) or set(signatures) != {"old_root_signature_hex", "recovery_signatures"} or not isinstance(signatures["recovery_signatures"], Mapping):
        raise ContractValidationError("transition signatures differ")
    payload = canonical(transition)
    recovery = signatures["recovery_signatures"]
    if any(entity not in registry for entity in recovery):
        raise ContractValidationError("unknown recovery controller")
    for entity, signature in recovery.items():
        _verify(registry[entity], signature, payload, f"recovery controller {entity}")
    mode = transition["mode"]
    if mode == "normal":
        if transition["compromised_root_id"] is not None or len(recovery) < 2:
            raise ContractValidationError("normal rotation lacks dual control")
        _verify(root["public_key_hex"], signatures["old_root_signature_hex"], payload, "old root")
    elif mode == "emergency":
        if transition["compromised_root_id"] != root["root_id"] or len(recovery) != 3 or signatures["old_root_signature_hex"] is not None:
            raise ContractValidationError("emergency recovery lacks unanimous independent control")
    else:
        raise ContractValidationError("root transition mode differs")
    result = {"schema_version": "worldmodel-trust-state/1.0", "epoch": transition["next_epoch"], "root": dict(new_root), "recovery_registry": dict(registry)}
    result["transition_id"] = hashlib.sha256(payload).hexdigest()[:16]
    result["accepted_mode"] = mode
    result["authority"] = {"runtime_active": False, "command_executed": False, "hardware_approved": False}
    return result


__all__ = ["rotate_root"]
