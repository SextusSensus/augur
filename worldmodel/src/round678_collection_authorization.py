"""Prepare and independently verify Round 678 collection authorizations."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from src.round678_fresh_simulator_collector import mani_skill_revision
from src.round678_protected_comparison_custody import canonical_id, sha256


class Round678CollectionAuthorizationError(ValueError):
    """Raised when collection authority is malformed, stale, or over-broad."""


AUTHORIZATION_KEYS = {
    "schema", "round", "authorized", "single_use", "runner_sha256",
    "collector_core_sha256", "collection_spec_sha256", "training_tensor_sha256",
    "simulator_revision_id", "episode_count", "candidate_count", "seed_base",
    "training_authorized", "choice_execution_authorized",
    "protected_outcome_open_authorized", "hardware_dispatch_authorized",
    "retry_authorized", "authorized_by", "authorization_nonce",
    "custodian_identity", "authorization_id",
}


def current_bindings(root: Path) -> dict[str, Any]:
    spec_path = root / "specs/round678_fresh_simulator_collection.json"
    import json

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    return {
        "runner_sha256": sha256(root / "collect_round678_fresh_simulator_campaign.py"),
        "collector_core_sha256": sha256(root / "src/round678_fresh_simulator_collector.py"),
        "collection_spec_sha256": sha256(spec_path),
        "training_tensor_sha256": sha256(root / "data/round678-development-training/training-tensors.npz"),
        "simulator_revision_id": canonical_id(mani_skill_revision()),
        "episode_count": 90,
        "candidate_count": 8,
        "seed_base": int(spec["seed_schedule"]["base"]),
    }


def build_authorization(
    root: Path,
    *,
    authorized: bool,
    authorized_by: str,
    custodian_identity: str,
    authorization_nonce: str,
) -> dict[str, Any]:
    for label, value in {
        "authorized_by": authorized_by,
        "custodian_identity": custodian_identity,
        "authorization_nonce": authorization_nonce,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise Round678CollectionAuthorizationError(f"{label} is required")
    record = {
        "schema": "worldmodel.round678.fresh-simulator-collection-authorization.v1",
        "round": 678,
        "authorized": bool(authorized),
        "single_use": True,
        **current_bindings(root),
        "training_authorized": False,
        "choice_execution_authorized": False,
        "protected_outcome_open_authorized": False,
        "hardware_dispatch_authorized": False,
        "retry_authorized": False,
        "authorized_by": authorized_by.strip(),
        "authorization_nonce": authorization_nonce.strip(),
        "custodian_identity": custodian_identity.strip(),
    }
    record["authorization_id"] = canonical_id(record)
    return record


def verify_authorization(root: Path, authorization: Mapping[str, Any], *, require_authorized: bool) -> dict[str, Any]:
    if set(authorization) != AUTHORIZATION_KEYS:
        raise Round678CollectionAuthorizationError("authorization fields differ")
    if authorization.get("schema") != "worldmodel.round678.fresh-simulator-collection-authorization.v1" or authorization.get("round") != 678:
        raise Round678CollectionAuthorizationError("authorization schema or round differs")
    if authorization.get("authorized") is not require_authorized:
        raise Round678CollectionAuthorizationError("authorization state differs from requested verification mode")
    if authorization.get("single_use") is not True or authorization.get("retry_authorized") is not False:
        raise Round678CollectionAuthorizationError("authorization is not one-use and zero-retry")
    forbidden = ("training_authorized", "choice_execution_authorized", "protected_outcome_open_authorized", "hardware_dispatch_authorized")
    if any(authorization.get(key) is not False for key in forbidden):
        raise Round678CollectionAuthorizationError("authorization crosses a forbidden authority boundary")
    if any(authorization.get(key) != value for key, value in current_bindings(root).items()):
        raise Round678CollectionAuthorizationError("authorization is stale or bound to different artifacts")
    if not all(isinstance(authorization.get(key), str) and authorization[key].strip() for key in ("authorized_by", "authorization_nonce", "custodian_identity")):
        raise Round678CollectionAuthorizationError("operator, nonce, or custodian identity is absent")
    unsigned = {key: value for key, value in authorization.items() if key != "authorization_id"}
    if authorization.get("authorization_id") != canonical_id(unsigned):
        raise Round678CollectionAuthorizationError("authorization identity differs")
    return {
        "schema": "worldmodel.round678.fresh-simulator-collection-authorization-verification.v1",
        "round": 678,
        "authorization_id": authorization["authorization_id"],
        "authorized": authorization["authorized"],
        "bindings_current": True,
        "authority_scope_exact": True,
        "single_use": True,
        "retry_authorized": False,
        "training_authorized": False,
        "choice_execution_authorized": False,
        "protected_outcome_open_authorized": False,
        "hardware_dispatch_authorized": False,
    }


__all__ = ["AUTHORIZATION_KEYS", "Round678CollectionAuthorizationError", "build_authorization", "current_bindings", "verify_authorization"]
