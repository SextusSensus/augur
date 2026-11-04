"""Typed, target-hidden causal episode manifest for paired long-horizon evaluation."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

ROOT_FIELDS = {"schema", "benchmark_id", "predecessor_evidence_identity", "time_unit", "horizons", "state_components", "action_components", "cases", "authority"}
CASE_FIELDS = {"case_id", "causal_group_id", "role", "embodiment_id", "regime", "intervention_id", "paired_case_id", "shared_history_receipt", "action_sequence_receipt", "target_commitments"}
HORIZONS = [1, 4, 8]
STATE_COMPONENTS = ["position", "orientation", "linear_velocity", "angular_velocity", "contact", "constraint"]
ACTION_COMPONENTS = ["joint_velocity", "base_velocity", "gripper"]
AUTHORITY = {"fixture_only": True, "targets_disclosed": False, "training_permitted": False, "external_evaluation_claimed": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}
PREDECESSOR = "7f0e6e19b24cad9896262fb7e7f360e9680d8cb2550703c8f8dbe4736f1f05d2"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _hex64(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("causal episode manifest is unreadable") from exc
    _reject(not isinstance(value, dict), "causal episode manifest root differs")
    return value


def validate_causal_episode_manifest(raw: Mapping[str, Any]) -> dict[str, Any]:
    _reject(not isinstance(raw, Mapping) or set(raw) != ROOT_FIELDS, "causal episode manifest fields differ")
    _reject(raw.get("schema") != "worldmodel.causal-episode-manifest.v1", "causal episode schema differs")
    _reject(raw.get("benchmark_id") != "round638-development-counterfactual-long-horizon-v1", "benchmark identity differs")
    _reject(raw.get("predecessor_evidence_identity") != PREDECESSOR, "Round 637 predecessor differs")
    _reject(raw.get("time_unit") != "second" or raw.get("horizons") != HORIZONS, "time or horizon contract differs")
    _reject(raw.get("state_components") != STATE_COMPONENTS or raw.get("action_components") != ACTION_COMPONENTS, "state or action coverage differs")
    _reject(raw.get("authority") != AUTHORITY, "causal episode authority differs")
    cases = raw.get("cases")
    _reject(not isinstance(cases, list) or len(cases) != 8, "exactly eight causal cases are required")
    by_id: dict[str, Mapping[str, Any]] = {}
    receipts: set[str] = set()
    for case in cases:
        _reject(not isinstance(case, Mapping) or set(case) != CASE_FIELDS, "causal case fields differ")
        for field in ("case_id", "causal_group_id", "embodiment_id", "intervention_id", "paired_case_id"):
            _reject(not isinstance(case[field], str) or not case[field], f"{field} differs")
        _reject(case["case_id"] in by_id, "causal case identity is duplicated")
        _reject(case["role"] not in {"calibration", "test"}, "causal case role differs")
        _reject(case["embodiment_id"] not in {"reference-arm-v1", "reference-mobile-v1"}, "embodiment coverage differs")
        _reject(case["regime"] not in {"free_motion", "contact", "obstacle"}, "regime coverage differs")
        _reject(not _hex64(case["shared_history_receipt"]) or not _hex64(case["action_sequence_receipt"]), "case receipt differs")
        targets = case["target_commitments"]
        _reject(not isinstance(targets, Mapping) or list(targets) != ["1", "4", "8"] or any(not _hex64(v) for v in targets.values()), "target commitments differ")
        _reject("target" in case or any("path" in key or "file" in key for key in case), "target disclosure differs")
        for receipt in [case["action_sequence_receipt"], *targets.values()]:
            _reject(receipt in receipts, "action or target receipt is reused")
            receipts.add(receipt)
        by_id[case["case_id"]] = case
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for case in cases:
        groups.setdefault(case["causal_group_id"], []).append(case)
        pair = by_id.get(case["paired_case_id"])
        _reject(pair is None or pair["paired_case_id"] != case["case_id"], "paired-case relation is not reciprocal")
        _reject(pair["causal_group_id"] != case["causal_group_id"] or pair["shared_history_receipt"] != case["shared_history_receipt"], "paired cases do not share history")
        _reject(pair["role"] != case["role"] or pair["embodiment_id"] != case["embodiment_id"] or pair["regime"] != case["regime"], "paired-case stratum differs")
        _reject(pair["intervention_id"] == case["intervention_id"] or pair["action_sequence_receipt"] == case["action_sequence_receipt"], "paired intervention is not distinct")
    _reject(len(groups) != 4 or any(len(rows) != 2 for rows in groups.values()), "four complete causal pairs are required")
    role_groups = {role: {c["causal_group_id"] for c in cases if c["role"] == role} for role in ("calibration", "test")}
    _reject(len(role_groups["calibration"]) != 2 or len(role_groups["test"]) != 2 or role_groups["calibration"] & role_groups["test"], "calibration/test causal groups differ")
    coverage = {(c["embodiment_id"], c["regime"]) for c in cases}
    required = {("reference-arm-v1", "contact"), ("reference-arm-v1", "free_motion"), ("reference-mobile-v1", "free_motion"), ("reference-mobile-v1", "obstacle")}
    _reject(coverage != required, "embodiment and regime coverage differs")
    return dict(raw)


def summarize(manifest: Mapping[str, Any]) -> dict[str, Any]:
    cases = manifest["cases"]
    return {"schema": "worldmodel.causal-episode-manifest-summary.v1", "benchmark_id": manifest["benchmark_id"], "predecessor_evidence_identity": manifest["predecessor_evidence_identity"], "case_count": len(cases), "causal_pair_count": len({c["causal_group_id"] for c in cases}), "calibration_case_count": sum(c["role"] == "calibration" for c in cases), "test_case_count": sum(c["role"] == "test" for c in cases), "horizons": manifest["horizons"], "hidden_target_commitment_count": sum(len(c["target_commitments"]) for c in cases), "target_bytes_in_package": 0, "fixture_only": True, "actual_external_evaluation_performed": False, "actual_training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}


def build_causal_episode_manifest(source: Path, output: Path) -> dict[str, Any]:
    manifest = validate_causal_episode_manifest(load_json(source))
    summary = summarize(manifest)
    summary["manifest_identity"] = digest(manifest)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory)
        (temp / "manifest.json").write_bytes(canonical(manifest))
        (temp / "summary.json").write_bytes(canonical(summary))
        files = {name: hashlib.sha256((temp / name).read_bytes()).hexdigest() for name in ("manifest.json", "summary.json")}
        envelope = {"schema": "worldmodel.causal-episode-manifest-package.v1", "manifest_identity": summary["manifest_identity"], "files": files}
        (temp / "artifact_manifest.json").write_bytes(canonical(envelope))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_causal_episode_manifest(output)


def inspect_causal_episode_manifest(package: Path) -> dict[str, Any]:
    envelope = load_json(package / "artifact_manifest.json")
    manifest = validate_causal_episode_manifest(load_json(package / "manifest.json"))
    summary = load_json(package / "summary.json")
    names = {"manifest.json", "summary.json"}
    _reject(envelope.get("schema") != "worldmodel.causal-episode-manifest-package.v1" or set(envelope.get("files", {})) != names, "causal package population differs")
    _reject(any(hashlib.sha256((package / name).read_bytes()).hexdigest() != envelope["files"][name] for name in names), "causal package receipt differs")
    identity = digest(manifest)
    _reject(envelope.get("manifest_identity") != identity or summary.get("manifest_identity") != identity, "causal manifest identity differs")
    expected = summarize(manifest)
    expected["manifest_identity"] = identity
    _reject(summary != expected, "causal manifest summary differs")
    _reject(any(summary.get(key) is not False for key in ("actual_external_evaluation_performed", "actual_training_executed", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")), "causal manifest authority differs")
    return {"package": envelope, "manifest": manifest, "summary": summary}


__all__ = ["build_causal_episode_manifest", "inspect_causal_episode_manifest", "summarize", "validate_causal_episode_manifest"]
