"""Metric-only validation checkpoint selection for the Round 633 protocol."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterable

from .contracts import ContractValidationError

HEX = set("0123456789abcdef")
ZERO = "0" * 64
METRIC = "position_rmse_m"


def _canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _id(value: Any) -> str:
    return _sha(_canonical(value))


def _hex(value: Any, name: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in HEX for c in value):
        raise ContractValidationError(f"{name} must be lowercase sha256")
    return value


def validate_candidate(row: Any) -> dict[str, Any]:
    keys = {"schema", "checkpoint_id", "optimizer_step", "report", "fixture_only"}
    if not isinstance(row, dict) or set(row) != keys or row["schema"] != "worldmodel.validation-selection-candidate.v1":
        raise ContractValidationError("invalid validation candidate shape")
    checkpoint_id = _hex(row["checkpoint_id"], "checkpoint_id")
    step = row["optimizer_step"]
    report = row["report"]
    if not isinstance(step, int) or isinstance(step, bool) or step < 0:
        raise ContractValidationError("optimizer_step must be nonnegative integer")
    report_keys = {"schema", "report_id", "role", "purpose", "access", "metrics"}
    if not isinstance(report, dict) or set(report) != report_keys:
        raise ContractValidationError("report must be scalar-metric-only")
    if report["schema"] != "worldmodel.validation-selection-metric-fixture.v1" or report["role"] != "validation" or report["purpose"] != "checkpoint-selection-metrics-only":
        raise ContractValidationError("report role or purpose mismatch")
    access = report["access"]
    expected_access = {"checkpoint_selection_allowed": True, "fit_allowed": False, "calibration_allowed": False, "raw_targets_returned": False, "raw_predictions_returned": False}
    if access != expected_access or set(report["metrics"]) != {METRIC}:
        raise ContractValidationError("selection report leaks data or authority")
    value = report["metrics"][METRIC]
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise ContractValidationError("selection metric must be finite and nonnegative")
    scientific = {k: v for k, v in report.items() if k != "report_id"}
    if _hex(report["report_id"], "report_id") != _id(scientific):
        raise ContractValidationError("report identity mismatch")
    if row["fixture_only"] is not True:
        raise ContractValidationError("Round 633 candidates must remain fixtures")
    return row


def select_validation_checkpoint(candidates: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = [validate_candidate(x) for x in candidates]
    if not rows or len({x["checkpoint_id"] for x in rows}) != len(rows):
        raise ContractValidationError("candidates must be nonempty and unique")
    chosen = min(rows, key=lambda x: (x["report"]["metrics"][METRIC], x["optimizer_step"], x["checkpoint_id"]))
    trace = [{"checkpoint_id": x["checkpoint_id"], "optimizer_step": x["optimizer_step"], METRIC: x["report"]["metrics"][METRIC], "report_id": x["report"]["report_id"]} for x in sorted(rows, key=lambda x: x["checkpoint_id"])]
    result = {
        "schema": "worldmodel.body-conditioned-validation-selection.v1",
        "role": "validation",
        "metric": METRIC,
        "direction": "minimize",
        "tie_break": "lowest-step-then-checkpoint-sha256",
        "candidate_trace": trace,
        "selected_checkpoint_id": chosen["checkpoint_id"],
        "selected_optimizer_step": chosen["optimizer_step"],
        "selected_report_id": chosen["report"]["report_id"],
        "fixture_only": True,
        "model_weights_changed": False,
        "recipe_changed": False,
        "normalization_changed": False,
        "calibration_performed": False,
        "targets_exposed": False,
        "training_executed": False,
        "physical_execution_authorized": False,
    }
    result["selection_id"] = _id(result)
    return result


def _fixture_report(value: float) -> dict[str, Any]:
    report = {"schema": "worldmodel.validation-selection-metric-fixture.v1", "role": "validation", "purpose": "checkpoint-selection-metrics-only", "access": {"checkpoint_selection_allowed": True, "fit_allowed": False, "calibration_allowed": False, "raw_targets_returned": False, "raw_predictions_returned": False}, "metrics": {METRIC: value}}
    report["report_id"] = _id(report)
    return report


def build_validation_selection_package(checkpoint_package: Path, output: Path) -> dict[str, Any]:
    checkpoint = json.loads((checkpoint_package / "checkpoint.json").read_text())
    upstream = _hex(checkpoint["checkpoint_id"], "upstream checkpoint_id")
    rows = []
    for label, step, value in (("step-500", 500, 0.12), ("step-250", 250, 0.12), ("step-750", 750, 0.15)):
        rows.append({"schema": "worldmodel.validation-selection-candidate.v1", "checkpoint_id": _sha((upstream + ":fixture:" + label).encode()), "optimizer_step": step, "report": _fixture_report(value), "fixture_only": True})
    selection = select_validation_checkpoint(rows)
    status = {"schema": "worldmodel.validation-selection-status.v1", "fixture_only": True, "weights_present": False, "actual_checkpoint_selected": False, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False, "upstream_initialized_checkpoint_id": upstream}
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as td:
        temp = Path(td)
        (temp / "candidates.jsonl").write_bytes(b"".join(_canonical(x) for x in rows))
        (temp / "selection.json").write_bytes(_canonical(selection))
        (temp / "status.json").write_bytes(_canonical(status))
        manifest = {"schema": "worldmodel.validation-selection-artifact-manifest.v1", "selection_id": selection["selection_id"], "files": {name: _sha((temp / name).read_bytes()) for name in ("candidates.jsonl", "selection.json", "status.json")}}
        (temp / "artifact_manifest.json").write_bytes(_canonical(manifest))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_validation_selection_package(output, checkpoint_package)


def inspect_validation_selection_package(package: Path, checkpoint_package: Path) -> dict[str, Any]:
    manifest = json.loads((package / "artifact_manifest.json").read_text())
    if set(manifest) != {"schema", "selection_id", "files"} or manifest["schema"] != "worldmodel.validation-selection-artifact-manifest.v1":
        raise ContractValidationError("invalid selection manifest")
    for name in ("candidates.jsonl", "selection.json", "status.json"):
        if name not in manifest["files"] or _sha((package / name).read_bytes()) != manifest["files"][name]:
            raise ContractValidationError("selection payload receipt mismatch")
    rows = [json.loads(x) for x in (package / "candidates.jsonl").read_text().splitlines()]
    recomputed = select_validation_checkpoint(rows)
    selection = json.loads((package / "selection.json").read_text())
    if selection != recomputed or selection["selection_id"] != manifest["selection_id"]:
        raise ContractValidationError("selection result mismatch")
    status = json.loads((package / "status.json").read_text())
    checkpoint = json.loads((checkpoint_package / "checkpoint.json").read_text())
    expected = {"schema": "worldmodel.validation-selection-status.v1", "fixture_only": True, "weights_present": False, "actual_checkpoint_selected": False, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False, "upstream_initialized_checkpoint_id": checkpoint["checkpoint_id"]}
    if status != expected:
        raise ContractValidationError("selection status or lineage mismatch")
    return {**selection, "status": status}
