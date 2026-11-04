"""Custody commitment and one-open authorization preparation for Round 678."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from src.round678_protected_comparison_custody import canonical_id, sha256, validate_fresh_input_package
from src.round678_protected_comparison_evaluation import validate_outcome_custody


class Round678ProtectedOpenAuthorizationError(ValueError):
    """Raised when one-open custody or authorization bindings differ."""


CUSTODY_KEYS = {"schema", "round", "input_custody_id", "choice_freeze_id", "episode_count", "protected_outcome_path", "protected_outcome_sha256", "held_separately_until_choice_freeze", "open_count", "retry_authorized", "custodian_identity", "outcome_custody_id"}
AUTH_KEYS = {"schema", "round", "authorized", "single_use", "campaign_sha256", "evaluator_sha256", "evaluation_core_sha256", "independent_verifier_sha256", "input_custody_id", "choice_freeze_id", "outcome_custody_id", "maximum_outcome_open_count", "retry_authorized", "authorized_by", "authorization_nonce", "authorization_id"}


def experiment_bindings(package_root: Path, manifest_path: Path, choice_freeze_path: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    input_custody = validate_fresh_input_package(package_root, manifest)
    freeze = json.loads(choice_freeze_path.read_text(encoding="utf-8"))
    if freeze.get("schema") != "worldmodel.round678.four-system-choice-freeze.v1" or freeze.get("round") != 678:
        raise Round678ProtectedOpenAuthorizationError("choice freeze schema or round differs")
    if freeze.get("choice_freeze_id") != canonical_id({key: value for key, value in freeze.items() if key != "choice_freeze_id"}):
        raise Round678ProtectedOpenAuthorizationError("choice freeze identity differs")
    if freeze.get("input_custody_id") != input_custody["custody_id"] or freeze.get("episode_count") != input_custody["episode_count"]:
        raise Round678ProtectedOpenAuthorizationError("choice freeze does not bind fresh input custody")
    if freeze.get("choice_count") != 4 * input_custody["episode_count"] or freeze.get("all_four_systems_complete") is not True:
        raise Round678ProtectedOpenAuthorizationError("all four choices are not frozen")
    if freeze.get("protected_outcome_open_count_at_freeze") != 0 or freeze.get("retry_authorized") is not False:
        raise Round678ProtectedOpenAuthorizationError("choice freeze is not outcome-blind and zero-retry")
    return manifest, input_custody, freeze


def build_outcome_custody(package_root: Path, manifest_path: Path, choice_freeze_path: Path, *, protected_outcome_path: str, custodian_identity: str) -> dict[str, Any]:
    if not isinstance(protected_outcome_path, str) or not protected_outcome_path.strip() or not isinstance(custodian_identity, str) or not custodian_identity.strip():
        raise Round678ProtectedOpenAuthorizationError("protected outcome path and custodian identity are required")
    _, input_custody, freeze = experiment_bindings(package_root, manifest_path, choice_freeze_path)
    relative = protected_outcome_path.replace("\\", "/")
    path = package_root / relative
    if not path.is_file() or path.resolve().parent != package_root.resolve() and package_root.resolve() not in path.resolve().parents:
        raise Round678ProtectedOpenAuthorizationError("protected outcome must be an existing file inside package root")
    record = {"schema": "worldmodel.round678.protected-outcome-custody.v1", "round": 678, "input_custody_id": input_custody["custody_id"], "choice_freeze_id": freeze["choice_freeze_id"], "episode_count": input_custody["episode_count"], "protected_outcome_path": relative, "protected_outcome_sha256": sha256(path), "held_separately_until_choice_freeze": True, "open_count": 0, "retry_authorized": False, "custodian_identity": custodian_identity.strip()}
    record["outcome_custody_id"] = canonical_id(record)
    return record


def authorization_bindings(root: Path, package_root: Path, manifest_path: Path, choice_freeze_path: Path, custody: Mapping[str, Any]) -> dict[str, str]:
    _, input_custody, freeze = experiment_bindings(package_root, manifest_path, choice_freeze_path)
    if set(custody) != CUSTODY_KEYS:
        raise Round678ProtectedOpenAuthorizationError("outcome custody fields differ")
    validated = validate_outcome_custody(dict(custody), input_custody_id=input_custody["custody_id"], choice_freeze_id=freeze["choice_freeze_id"], episode_count=input_custody["episode_count"])
    return {"campaign_sha256": sha256(root / "specs/round678_protected_comparison_campaign.json"), "evaluator_sha256": sha256(root / "run_round678_protected_comparison_once.py"), "evaluation_core_sha256": sha256(root / "src/round678_protected_comparison_evaluation.py"), "independent_verifier_sha256": sha256(root / "src/round678_protected_result_verifier.py"), "input_custody_id": input_custody["custody_id"], "choice_freeze_id": freeze["choice_freeze_id"], "outcome_custody_id": validated["outcome_custody_id"]}


def build_authorization(root: Path, package_root: Path, manifest_path: Path, choice_freeze_path: Path, custody: Mapping[str, Any], *, authorized: bool, authorized_by: str, authorization_nonce: str) -> dict[str, Any]:
    if not isinstance(authorized_by, str) or not authorized_by.strip() or not isinstance(authorization_nonce, str) or not authorization_nonce.strip():
        raise Round678ProtectedOpenAuthorizationError("independent operator identity and unique nonce are required")
    if authorized_by.strip() == custody.get("custodian_identity"):
        raise Round678ProtectedOpenAuthorizationError("outcome custodian and opening operator must be distinct")
    record = {"schema": "worldmodel.round678.protected-comparison-authorization.v1", "round": 678, "authorized": bool(authorized), "single_use": True, **authorization_bindings(root, package_root, manifest_path, choice_freeze_path, custody), "maximum_outcome_open_count": 1 if authorized else 0, "retry_authorized": False, "authorized_by": authorized_by.strip(), "authorization_nonce": authorization_nonce.strip()}
    record["authorization_id"] = canonical_id(record)
    return record


def verify_authorization(root: Path, package_root: Path, manifest_path: Path, choice_freeze_path: Path, custody: Mapping[str, Any], authorization: Mapping[str, Any], *, require_authorized: bool) -> dict[str, Any]:
    if set(authorization) != AUTH_KEYS or authorization.get("schema") != "worldmodel.round678.protected-comparison-authorization.v1" or authorization.get("round") != 678:
        raise Round678ProtectedOpenAuthorizationError("protected authorization fields, schema, or round differ")
    expected_open_count = 1 if require_authorized else 0
    if authorization.get("authorized") is not require_authorized or authorization.get("single_use") is not True or authorization.get("maximum_outcome_open_count") != expected_open_count or authorization.get("retry_authorized") is not False:
        raise Round678ProtectedOpenAuthorizationError("protected authorization lifecycle differs")
    bindings = authorization_bindings(root, package_root, manifest_path, choice_freeze_path, custody)
    if any(authorization.get(key) != value for key, value in bindings.items()):
        raise Round678ProtectedOpenAuthorizationError("protected authorization binding differs")
    if not isinstance(authorization.get("authorized_by"), str) or not authorization["authorized_by"].strip() or not isinstance(authorization.get("authorization_nonce"), str) or not authorization["authorization_nonce"].strip():
        raise Round678ProtectedOpenAuthorizationError("independent operator identity or nonce is absent")
    if authorization["authorized_by"].strip() == custody.get("custodian_identity"):
        raise Round678ProtectedOpenAuthorizationError("outcome custodian and opening operator must be distinct")
    if authorization.get("authorization_id") != canonical_id({key: value for key, value in authorization.items() if key != "authorization_id"}):
        raise Round678ProtectedOpenAuthorizationError("protected authorization identity differs")
    return {"schema": "worldmodel.round678.protected-open-authorization-verification.v1", "round": 678, "authorization_id": authorization["authorization_id"], "authorized": require_authorized, **bindings, "maximum_outcome_open_count": expected_open_count, "bindings_current": True, "metadata_only_verification": True, "protected_outcome_bytes_read": False, "single_use": True, "retry_authorized": False, "hardware_dispatch_authorized": False}


__all__ = ["AUTH_KEYS", "CUSTODY_KEYS", "Round678ProtectedOpenAuthorizationError", "authorization_bindings", "build_authorization", "build_outcome_custody", "experiment_bindings", "verify_authorization"]
