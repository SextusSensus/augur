"""Build and verify the exact four-run Round 678 training authorization package."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from src.round678_protected_comparison_custody import canonical_id, sha256


class Round678TrainingAuthorizationError(ValueError):
    """Raised when the training authorization campaign is stale or malformed."""


AUTH_KEYS = {"schema", "authorized", "one_use", "run_id", "maximum_optimizer_steps", "campaign_sha256", "runner_sha256", "preflight_evidence_id", "training_tensor_sha256"}
MANIFEST_KEYS = {"schema", "round", "authorized", "one_use", "retry_authorized", "authorized_by", "independent_oversight_identity", "campaign_nonce", "campaign_sha256", "runner_sha256", "runner_seal_sha256", "preflight_evidence_id", "training_tensor_sha256", "run_count", "total_maximum_optimizer_steps", "run_files", "calibration_access_authorized", "protected_access_authorized", "hardware_dispatch_authorized", "deployment_approved", "physical_execution_authorized", "package_id"}


def frozen_runs(root: Path) -> list[dict[str, Any]]:
    campaign = json.loads((root / "specs/round678_baseline_training_campaign.json").read_text(encoding="utf-8"))
    return [campaign["tdmpc2"], *campaign["task_policies"]["runs"]]


def current_bindings(root: Path) -> dict[str, str]:
    campaign_path = root / "specs/round678_baseline_training_campaign.json"
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    preflight = json.loads((root / "build-round678-comparison/baseline-training-runner-preflight.json").read_text(encoding="utf-8"))
    return {
        "campaign_sha256": sha256(campaign_path),
        "runner_sha256": sha256(root / "train_round678_baseline_run.py"),
        "runner_seal_sha256": sha256(root / "specs/round678_executable_training_runner_seal.json"),
        "preflight_evidence_id": preflight["evidence_id"],
        "training_tensor_sha256": campaign["training_tensor_sha256"],
    }


def build_package(root: Path, *, authorized: bool, authorized_by: str, independent_oversight_identity: str, campaign_nonce: str) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    for label, value in {"authorized_by": authorized_by, "independent_oversight_identity": independent_oversight_identity, "campaign_nonce": campaign_nonce}.items():
        if not isinstance(value, str) or not value.strip():
            raise Round678TrainingAuthorizationError(f"{label} is required")
    bindings = current_bindings(root)
    authorizations: dict[str, dict[str, Any]] = {}
    for run in frozen_runs(root):
        run_id = run["run_id"]
        authorizations[f"{run_id}.authorization.json"] = {
            "schema": "worldmodel.round678.baseline-run-authorization.v1",
            "authorized": bool(authorized),
            "one_use": True,
            "run_id": run_id,
            "maximum_optimizer_steps": int(run["optimizer_steps"]) if authorized else 0,
            "campaign_sha256": bindings["campaign_sha256"],
            "runner_sha256": bindings["runner_sha256"],
            "preflight_evidence_id": bindings["preflight_evidence_id"],
            "training_tensor_sha256": bindings["training_tensor_sha256"],
        }
    run_files = {name: canonical_id(record) for name, record in authorizations.items()}
    manifest = {
        "schema": "worldmodel.round678.baseline-training-authorization-package.v1",
        "round": 678,
        "authorized": bool(authorized),
        "one_use": True,
        "retry_authorized": False,
        "authorized_by": authorized_by.strip(),
        "independent_oversight_identity": independent_oversight_identity.strip(),
        "campaign_nonce": campaign_nonce.strip(),
        **bindings,
        "run_count": 4,
        "total_maximum_optimizer_steps": sum(int(run["optimizer_steps"]) for run in frozen_runs(root)) if authorized else 0,
        "run_files": run_files,
        "calibration_access_authorized": False,
        "protected_access_authorized": False,
        "hardware_dispatch_authorized": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    manifest["package_id"] = canonical_id(manifest)
    return manifest, authorizations


def verify_package(root: Path, manifest: Mapping[str, Any], authorizations: Mapping[str, Mapping[str, Any]], *, require_authorized: bool) -> dict[str, Any]:
    if set(manifest) != MANIFEST_KEYS or manifest.get("schema") != "worldmodel.round678.baseline-training-authorization-package.v1" or manifest.get("round") != 678:
        raise Round678TrainingAuthorizationError("authorization package manifest differs")
    if manifest.get("authorized") is not require_authorized or manifest.get("one_use") is not True or manifest.get("retry_authorized") is not False:
        raise Round678TrainingAuthorizationError("authorization state or lifecycle differs")
    forbidden = ("calibration_access_authorized", "protected_access_authorized", "hardware_dispatch_authorized", "deployment_approved", "physical_execution_authorized")
    if any(manifest.get(key) is not False for key in forbidden):
        raise Round678TrainingAuthorizationError("authorization package crosses a forbidden boundary")
    if not all(isinstance(manifest.get(key), str) and manifest[key].strip() for key in ("authorized_by", "independent_oversight_identity", "campaign_nonce")):
        raise Round678TrainingAuthorizationError("operator, oversight, or nonce is absent")
    bindings = current_bindings(root)
    if any(manifest.get(key) != value for key, value in bindings.items()):
        raise Round678TrainingAuthorizationError("authorization package binding is stale")
    if manifest.get("package_id") != canonical_id({key: value for key, value in manifest.items() if key != "package_id"}):
        raise Round678TrainingAuthorizationError("authorization package identity differs")
    runs = frozen_runs(root)
    expected_names = {f"{run['run_id']}.authorization.json" for run in runs}
    if set(authorizations) != expected_names or set(manifest.get("run_files", {})) != expected_names or manifest.get("run_count") != 4:
        raise Round678TrainingAuthorizationError("four-run authorization set differs")
    expected_total = sum(int(run["optimizer_steps"]) for run in runs) if require_authorized else 0
    if manifest.get("total_maximum_optimizer_steps") != expected_total:
        raise Round678TrainingAuthorizationError("campaign optimizer ceiling differs")
    by_id = {run["run_id"]: run for run in runs}
    for name, authorization in authorizations.items():
        if set(authorization) != AUTH_KEYS or manifest["run_files"].get(name) != canonical_id(dict(authorization)):
            raise Round678TrainingAuthorizationError("run authorization fields or commitment differ")
        run = by_id.get(authorization.get("run_id"))
        expected_steps = int(run["optimizer_steps"]) if require_authorized and run else 0
        if run is None or authorization.get("schema") != "worldmodel.round678.baseline-run-authorization.v1" or authorization.get("authorized") is not require_authorized or authorization.get("one_use") is not True or authorization.get("maximum_optimizer_steps") != expected_steps:
            raise Round678TrainingAuthorizationError("run authorization scope differs")
        for key in ("campaign_sha256", "runner_sha256", "preflight_evidence_id", "training_tensor_sha256"):
            if authorization.get(key) != bindings[key]:
                raise Round678TrainingAuthorizationError("run authorization binding differs")
    return {"schema": "worldmodel.round678.baseline-training-authorization-package-verification.v1", "round": 678, "package_id": manifest["package_id"], "authorized": require_authorized, "run_count": 4, "maximum_optimizer_steps": expected_total, "bindings_current": True, "scope_exact": True, "retry_authorized": False, "protected_access_authorized": False, "hardware_dispatch_authorized": False}


__all__ = ["AUTH_KEYS", "MANIFEST_KEYS", "Round678TrainingAuthorizationError", "build_package", "current_bindings", "frozen_runs", "verify_package"]
