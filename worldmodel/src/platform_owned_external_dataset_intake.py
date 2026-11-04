"""Validate and bind an external paired-intervention trajectory dataset."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
from .platform_owned_training_execution_authorization import inspect_authorization

ROLES = ("train", "validation", "calibration", "test")
IDENTITY_KEYS = ("causal_group_id", "episode_id", "environment_id", "session_id", "source_id")
COMPONENTS = ["position", "orientation", "linear_velocity", "angular_velocity", "contact_state", "constraint_state"]
UNITS = {"position": "m", "orientation": "rad", "linear_velocity": "m/s", "angular_velocity": "rad/s", "action": "normalized_command", "time": "s"}
TOP_FIELDS = {"schema", "dataset_id", "source", "units", "horizon_steps", "step_seconds", "state_components", "action_width", "causal_groups", "authority"}
GROUP_FIELDS = {*IDENTITY_KEYS, "lifecycle_role", "embodiment_id", "regime", "history", "history_valid", "branches"}
BRANCH_FIELDS = {"branch_id", "intervention", "actions", "action_valid", "targets", "target_valid"}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: raise ContractValidationError("external dataset is unreadable") from exc
    reject(not isinstance(value, dict), "external dataset root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vector(value: Any, width: int, label: str) -> list[float]:
    reject(not isinstance(value, list) or len(value) != width, label + " width differs")
    reject(any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(float(item)) for item in value), label + " contains nonfinite values")
    return [float(item) for item in value]


def validate_dataset(raw: Mapping[str, Any]) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != TOP_FIELDS, "external dataset fields differ")
    reject(raw.get("schema") != "worldmodel.external-causal-trajectory-dataset.v1", "external dataset schema differs")
    reject(not isinstance(raw.get("dataset_id"), str) or not raw["dataset_id"], "external dataset identity differs")
    source, authority = raw.get("source"), raw.get("authority")
    reject(not isinstance(source, Mapping) or set(source) != {"provider", "license", "collected_at_utc", "source_id"} or any(not isinstance(source[k], str) or not source[k] for k in source), "external dataset provenance differs")
    reject(authority != {"declared_external": True, "repository_fixture": False, "training_executed": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}, "external dataset authority differs")
    reject(raw.get("units") != UNITS or raw.get("horizon_steps") != [1, 4, 8] or raw.get("state_components") != COMPONENTS or raw.get("action_width") != 3, "external dataset semantics differ")
    reject(isinstance(raw.get("step_seconds"), bool) or not isinstance(raw.get("step_seconds"), (int, float)) or not math.isfinite(float(raw["step_seconds"])) or raw["step_seconds"] <= 0, "external dataset timestep differs")
    groups = raw.get("causal_groups"); reject(not isinstance(groups, list) or len(groups) < 4, "external dataset groups differ")
    seen_group: set[str] = set(); role_values = {role: {key: set() for key in IDENTITY_KEYS} for role in ROLES}
    for group in groups:
        reject(not isinstance(group, Mapping) or set(group) != GROUP_FIELDS, "external dataset group fields differ")
        role = group.get("lifecycle_role"); reject(role not in ROLES, "external dataset role differs")
        for key in IDENTITY_KEYS:
            value = group.get(key); reject(not isinstance(value, str) or not value, "external dataset identity key differs")
            role_values[role][key].add(value)
        reject(group["causal_group_id"] in seen_group, "external dataset duplicate causal group")
        seen_group.add(group["causal_group_id"])
        reject(not isinstance(group.get("embodiment_id"), str) or not group["embodiment_id"] or group.get("regime") not in {"free_motion", "contact", "obstacle"}, "external dataset group semantics differ")
        history, history_valid = group.get("history"), group.get("history_valid")
        reject(not isinstance(history, list) or not history or not isinstance(history_valid, list) or len(history) != len(history_valid) or any(type(item) is not bool for item in history_valid), "external dataset history mask differs")
        for row in history: vector(row, 6, "external dataset history")
        branches = group.get("branches"); reject(not isinstance(branches, list) or len(branches) != 2, "external dataset causal branches differ")
        branch_ids, interventions = set(), set()
        for branch in branches:
            reject(not isinstance(branch, Mapping) or set(branch) != BRANCH_FIELDS, "external dataset branch fields differ")
            branch_ids.add(branch.get("branch_id")); interventions.add(branch.get("intervention"))
            actions, action_valid = branch.get("actions"), branch.get("action_valid")
            reject(not isinstance(actions, list) or len(actions) < 8 or not isinstance(action_valid, list) or len(actions) != len(action_valid) or any(type(item) is not bool for item in action_valid), "external dataset action mask differs")
            for row in actions: vector(row, 3, "external dataset action")
            targets, target_valid = branch.get("targets"), branch.get("target_valid")
            reject(not isinstance(targets, list) or len(targets) != 3 or not isinstance(target_valid, list) or len(target_valid) != 3 or any(type(item) is not bool for item in target_valid), "external dataset target mask differs")
            for row in targets: vector(row, 6, "external dataset target")
        reject(len(branch_ids) != 2 or None in branch_ids or len(interventions) != 2 or None in interventions, "external dataset causal pairing differs")
    reject(any(not role_values[role]["causal_group_id"] for role in ROLES), "external dataset role coverage differs")
    for first_index, first in enumerate(ROLES):
        for second in ROLES[first_index + 1:]:
            for key in IDENTITY_KEYS:
                reject(bool(role_values[first][key] & role_values[second][key]), "external dataset role leakage: " + key)
    return dict(raw)


def compile_intake(raw: Mapping[str, Any], authorization: Mapping[str, Any]) -> dict[str, Any]:
    dataset = validate_dataset(raw)
    reject(authorization.get("status") != "authorized_for_bounded_external_execution", "external dataset intake lacks execution authorization")
    encoded = canonical(dataset); dataset_sha = hashlib.sha256(encoded).hexdigest()
    reject(authorization.get("dataset_sha256") != dataset_sha or authorization.get("dataset_bytes") != len(encoded), "external dataset authorization content differs")
    role_counts = {role: 0 for role in ROLES}; public_groups, test_commitments = [], []
    for group in dataset["causal_groups"]:
        role = group["lifecycle_role"]; role_counts[role] += 1
        public = {key: value for key, value in group.items() if key != "branches"}; public["branches"] = []
        for branch in group["branches"]:
            branch_public = {key: value for key, value in branch.items() if key not in {"targets", "target_valid"}}
            target_digest = hashlib.sha256(canonical({"targets": branch["targets"], "target_valid": branch["target_valid"]})).hexdigest()
            if role == "test":
                branch_public["target_commitment"] = target_digest
                test_commitments.append({"causal_group_id": group["causal_group_id"], "branch_id": branch["branch_id"], "target_commitment": target_digest})
            else:
                branch_public["targets"] = branch["targets"]; branch_public["target_valid"] = branch["target_valid"]
            public["branches"].append(branch_public)
        public_groups.append(public)
    record = {"schema": "worldmodel.platform-owned-external-dataset-intake.v1", "dataset_id": dataset["dataset_id"], "dataset_sha256": dataset_sha, "authorization_id": authorization["authorization_id"], "role_counts": role_counts, "causal_group_count": len(dataset["causal_groups"]), "embodiment_count": len({g["embodiment_id"] for g in dataset["causal_groups"]}), "regime_coverage": sorted({g["regime"] for g in dataset["causal_groups"]}), "public_groups": public_groups, "blind_test_target_commitments": test_commitments, "blind_test_targets_exposed": False, "role_isolation_keys": list(IDENTITY_KEYS), "user_loader_code_required": False, "user_callbacks_required": 0, "rows_consumed_for_training": 0, "optimizer_steps": 0, "checkpoint_writes": 0, "actual_training_executed": False, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    record["intake_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record


def build_intake(dataset_path: Path, authorization_package: Path, authorization_request: Path, output: Path) -> dict[str, Any]:
    authorization = inspect_authorization(authorization_package, authorization_request)["authorization"]
    record = compile_intake(load(dataset_path), authorization); output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory); artifact = temp / "dataset_intake.json"; artifact.write_bytes(canonical(record)); manifest = {"schema": "worldmodel.platform-owned-external-dataset-intake-package.v1", "intake_id": record["intake_id"], "files": {artifact.name: sha(artifact)}}; (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists(): shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_intake(output, dataset_path, authorization_package, authorization_request)


def inspect_intake(package: Path, dataset_path: Path, authorization_package: Path, authorization_request: Path) -> dict[str, Any]:
    manifest, record = load(package / "artifact_manifest.json"), load(package / "dataset_intake.json"); authorization = inspect_authorization(authorization_package, authorization_request)["authorization"]; expected = compile_intake(load(dataset_path), authorization)
    reject(manifest != {"schema": "worldmodel.platform-owned-external-dataset-intake-package.v1", "intake_id": record.get("intake_id"), "files": {"dataset_intake.json": sha(package / "dataset_intake.json")}}, "external dataset intake package differs")
    reject(record != expected, "external dataset intake record differs"); return {"package": manifest, "intake": record}


__all__ = ["COMPONENTS", "IDENTITY_KEYS", "ROLES", "UNITS", "build_intake", "compile_intake", "inspect_intake", "validate_dataset"]
