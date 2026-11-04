"""Build and verify Round 678 outcome-blind choice-freeze authorization."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from src.round678_protected_comparison_custody import canonical_id, sha256, validate_fresh_input_package


class Round678ChoiceAuthorizationError(ValueError):
    """Raised when choice-freeze authorization inputs or scope differ."""


AUTH_KEYS = {"schema", "round", "authorized", "single_use", "runner_sha256", "choice_core_sha256", "provider_bundle_sha256", "completion_id", "input_manifest_sha256", "input_custody_id", "episode_count", "protected_outcome_open_authorized", "hardware_dispatch_authorized", "retry_authorized", "authorized_by", "authorization_nonce", "authorization_id"}


def derive_bindings(root: Path, package_root: Path, manifest_path: Path, completion_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    custody = validate_fresh_input_package(package_root, manifest)
    completion = json.loads(completion_path.read_text(encoding="utf-8"))
    unsigned = {key: value for key, value in completion.items() if key != "completion_id"}
    if completion.get("schema") != "worldmodel.round678.completed-baseline-training-campaign.v1" or completion.get("round") != 678 or completion.get("verification_passed") is not True:
        raise Round678ChoiceAuthorizationError("verified training completion certificate is absent")
    if completion.get("completion_id") != canonical_id(unsigned) or completion.get("verifier_module_sha256") != sha256(root / "src/round678_training_completion.py"):
        raise Round678ChoiceAuthorizationError("training completion identity or verifier differs")
    if completion.get("run_count") != 4 or completion.get("retry_count") != 0 or completion.get("calibration_or_protected_access") is not False:
        raise Round678ChoiceAuthorizationError("training completion inventory or authority differs")
    if any(completion.get(key) is not True for key in ("all_terminal_checkpoints_strictly_loaded", "all_authorizations_verified", "all_resources_accounted")):
        raise Round678ChoiceAuthorizationError("training completion gates are incomplete")
    return {
        "runner_sha256": sha256(root / "run_round678_four_system_choice_freeze.py"),
        "choice_core_sha256": sha256(root / "src/round678_choice_execution.py"),
        "provider_bundle_sha256": sha256(root / "src/round678_trained_provider_bundle.py"),
        "completion_id": completion["completion_id"],
        "input_manifest_sha256": sha256(manifest_path),
        "input_custody_id": custody["custody_id"],
        "episode_count": custody["episode_count"],
    }


def build_authorization(root: Path, package_root: Path, manifest_path: Path, completion_path: Path, *, authorized: bool, authorized_by: str, authorization_nonce: str) -> dict[str, Any]:
    if not isinstance(authorized_by, str) or not authorized_by.strip() or not isinstance(authorization_nonce, str) or not authorization_nonce.strip():
        raise Round678ChoiceAuthorizationError("operator identity and unique nonce are required")
    record = {
        "schema": "worldmodel.round678.four-system-choice-authorization.v1",
        "round": 678,
        "authorized": bool(authorized),
        "single_use": True,
        **derive_bindings(root, package_root, manifest_path, completion_path),
        "protected_outcome_open_authorized": False,
        "hardware_dispatch_authorized": False,
        "retry_authorized": False,
        "authorized_by": authorized_by.strip(),
        "authorization_nonce": authorization_nonce.strip(),
    }
    record["authorization_id"] = canonical_id(record)
    return record


def verify_authorization(root: Path, package_root: Path, manifest_path: Path, completion_path: Path, authorization: Mapping[str, Any], *, require_authorized: bool) -> dict[str, Any]:
    if set(authorization) != AUTH_KEYS or authorization.get("schema") != "worldmodel.round678.four-system-choice-authorization.v1" or authorization.get("round") != 678:
        raise Round678ChoiceAuthorizationError("choice authorization fields, schema, or round differ")
    if authorization.get("authorized") is not require_authorized or authorization.get("single_use") is not True or authorization.get("retry_authorized") is not False:
        raise Round678ChoiceAuthorizationError("choice authorization lifecycle differs")
    if authorization.get("protected_outcome_open_authorized") is not False or authorization.get("hardware_dispatch_authorized") is not False:
        raise Round678ChoiceAuthorizationError("choice authorization crosses outcome or hardware authority")
    bindings = derive_bindings(root, package_root, manifest_path, completion_path)
    if any(authorization.get(key) != value for key, value in bindings.items()):
        raise Round678ChoiceAuthorizationError("choice authorization binding differs")
    if not isinstance(authorization.get("authorized_by"), str) or not authorization["authorized_by"].strip() or not isinstance(authorization.get("authorization_nonce"), str) or not authorization["authorization_nonce"].strip():
        raise Round678ChoiceAuthorizationError("choice operator identity or nonce is absent")
    if authorization.get("authorization_id") != canonical_id({key: value for key, value in authorization.items() if key != "authorization_id"}):
        raise Round678ChoiceAuthorizationError("choice authorization identity differs")
    return {"schema": "worldmodel.round678.four-system-choice-authorization-verification.v1", "round": 678, "authorization_id": authorization["authorization_id"], "authorized": require_authorized, **bindings, "provider_execution_budget": 4 * bindings["episode_count"], "bindings_current": True, "outcome_blind": True, "single_use": True, "retry_authorized": False, "protected_outcome_open_authorized": False, "hardware_dispatch_authorized": False}


__all__ = ["AUTH_KEYS", "Round678ChoiceAuthorizationError", "build_authorization", "derive_bindings", "verify_authorization"]
