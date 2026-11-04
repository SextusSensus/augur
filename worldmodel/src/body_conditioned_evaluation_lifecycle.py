"""Fail-closed calibration and single-use final-test lifecycle for Round 633."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .contracts import ContractValidationError
from .body_conditioned_validation_selection import inspect_validation_selection_package

HEX = set("0123456789abcdef")


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hex64(value: Any, name: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(x not in HEX for x in value):
        raise ContractValidationError(f"{name} must be lowercase sha256")
    return value


def _validate_report(report: Any, role: str) -> dict[str, Any]:
    keys = {"schema", "report_id", "role", "purpose", "access", "metrics", "fixture_only"}
    if not isinstance(report, dict) or set(report) != keys or report["schema"] != "worldmodel.evaluation-lifecycle-metric-fixture.v1" or report["role"] != role or report["fixture_only"] is not True:
        raise ContractValidationError("invalid lifecycle metric fixture")
    purposes = {"calibration": "calibration-only-after-selection", "test": "final-metrics-only"}
    expected_access = {
        "calibration": {"calibration_allowed": True, "checkpoint_selection_allowed": False, "fit_allowed": False, "hyperparameter_selection_allowed": False, "final_reporting_only": False, "raw_predictions_returned": False, "raw_targets_returned": False},
        "test": {"calibration_allowed": False, "checkpoint_selection_allowed": False, "fit_allowed": False, "hyperparameter_selection_allowed": False, "final_reporting_only": True, "raw_predictions_returned": False, "raw_targets_returned": False},
    }
    if report["purpose"] != purposes[role] or report["access"] != expected_access[role]:
        raise ContractValidationError("role authority mismatch")
    allowed = {"calibration": {"temperature", "aleatoric_scale"}, "test": {"position_rmse_m"}}[role]
    if set(report["metrics"]) != allowed or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) or x < 0 for x in report["metrics"].values()):
        raise ContractValidationError("metric-only report invalid")
    scientific = {k: v for k, v in report.items() if k != "report_id"}
    if hex64(report["report_id"], "report_id") != digest(scientific):
        raise ContractValidationError("report identity mismatch")
    return report


def initial_lifecycle(selection_package: Path, checkpoint_package: Path) -> dict[str, Any]:
    selection = inspect_validation_selection_package(selection_package, checkpoint_package)
    if not selection["fixture_only"] or selection["calibration_performed"]:
        raise ContractValidationError("selection is not eligible for fixture calibration")
    state = {"schema": "worldmodel.body-conditioned-evaluation-lifecycle.v1", "selection_id": selection["selection_id"], "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_optimizer_step": selection["selected_optimizer_step"], "fixture_only": True, "phase": "selected", "calibration_report_id": None, "calibration_parameters": None, "test_open_token": None, "test_report_id": None, "test_open_count": 0, "model_weights_changed": False, "checkpoint_changed": False, "hyperparameters_changed": False, "normalization_changed": False, "training_executed": False, "physical_execution_authorized": False}
    state["state_id"] = digest(state)
    return state


def apply_calibration(state: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    validate_state(state)
    report = _validate_report(report, "calibration")
    if state["phase"] != "selected" or state["calibration_report_id"] is not None:
        raise ContractValidationError("calibration requires one selected checkpoint and is single-use")
    out = {k: v for k, v in state.items() if k != "state_id"}
    out.update({"phase": "calibrated", "calibration_report_id": report["report_id"], "calibration_parameters": report["metrics"]})
    out["test_open_token"] = digest({"selection_id": out["selection_id"], "checkpoint_id": out["selected_checkpoint_id"], "calibration_report_id": out["calibration_report_id"], "purpose": "single-use-final-test"})
    out["state_id"] = digest(out)
    return out


def open_final_test(state: dict[str, Any], token: str, report: dict[str, Any]) -> dict[str, Any]:
    validate_state(state)
    report = _validate_report(report, "test")
    if state["phase"] != "calibrated" or state["test_open_count"] != 0 or hex64(token, "test token") != state["test_open_token"]:
        raise ContractValidationError("final test requires calibrated state and exact unused token")
    out = {k: v for k, v in state.items() if k != "state_id"}
    out.update({"phase": "finalized", "test_report_id": report["report_id"], "test_open_count": 1, "test_open_token": None})
    out["state_id"] = digest(out)
    return out


def validate_state(state: Any) -> dict[str, Any]:
    required = {"schema", "selection_id", "selected_checkpoint_id", "selected_optimizer_step", "fixture_only", "phase", "calibration_report_id", "calibration_parameters", "test_open_token", "test_report_id", "test_open_count", "model_weights_changed", "checkpoint_changed", "hyperparameters_changed", "normalization_changed", "training_executed", "physical_execution_authorized", "state_id"}
    if not isinstance(state, dict) or set(state) != required or state["schema"] != "worldmodel.body-conditioned-evaluation-lifecycle.v1":
        raise ContractValidationError("invalid lifecycle state")
    scientific = {k: v for k, v in state.items() if k != "state_id"}
    if hex64(state["state_id"], "state_id") != digest(scientific):
        raise ContractValidationError("lifecycle identity mismatch")
    hex64(state["selection_id"], "selection_id"); hex64(state["selected_checkpoint_id"], "selected_checkpoint_id")
    if state["fixture_only"] is not True or state["phase"] not in {"selected", "calibrated", "finalized"} or state["test_open_count"] not in {0, 1}:
        raise ContractValidationError("invalid lifecycle phase")
    if any(state[k] is not False for k in ("model_weights_changed", "checkpoint_changed", "hyperparameters_changed", "normalization_changed", "training_executed", "physical_execution_authorized")):
        raise ContractValidationError("lifecycle mutation or authority escalation")
    if state["phase"] == "selected" and any(state[k] is not None for k in ("calibration_report_id", "calibration_parameters", "test_open_token", "test_report_id")):
        raise ContractValidationError("selected phase contains later-role data")
    if state["phase"] == "calibrated" and (state["calibration_report_id"] is None or state["test_open_token"] is None or state["test_report_id"] is not None or state["test_open_count"] != 0):
        raise ContractValidationError("invalid calibrated phase")
    if state["phase"] == "finalized" and (state["calibration_report_id"] is None or state["test_report_id"] is None or state["test_open_token"] is not None or state["test_open_count"] != 1):
        raise ContractValidationError("invalid finalized phase")
    return state


def fixture_report(role: str, metrics: dict[str, float]) -> dict[str, Any]:
    purposes = {"calibration": "calibration-only-after-selection", "test": "final-metrics-only"}
    access = {"calibration_allowed": role == "calibration", "checkpoint_selection_allowed": False, "fit_allowed": False, "hyperparameter_selection_allowed": False, "final_reporting_only": role == "test", "raw_predictions_returned": False, "raw_targets_returned": False}
    report = {"schema": "worldmodel.evaluation-lifecycle-metric-fixture.v1", "role": role, "purpose": purposes[role], "access": access, "metrics": metrics, "fixture_only": True}
    report["report_id"] = digest(report)
    return report


def build_lifecycle_package(selection_package: Path, checkpoint_package: Path, output: Path) -> dict[str, Any]:
    selected = initial_lifecycle(selection_package, checkpoint_package)
    calibration = fixture_report("calibration", {"temperature": 1.0, "aleatoric_scale": 1.0})
    calibrated = apply_calibration(selected, calibration)
    test = fixture_report("test", {"position_rmse_m": 0.125})
    finalized = open_final_test(calibrated, calibrated["test_open_token"], test)
    status = {"schema": "worldmodel.evaluation-lifecycle-status.v1", "fixture_only": True, "actual_checkpoint_selected": False, "actual_calibration_performed": False, "actual_final_test_opened": False, "weights_present": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    files = {"selected.json": selected, "calibration-report.json": calibration, "calibrated.json": calibrated, "test-report.json": test, "finalized.json": finalized, "status.json": status}
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as td:
        temp = Path(td)
        for name, value in files.items(): (temp / name).write_bytes(canonical(value))
        manifest = {"schema": "worldmodel.evaluation-lifecycle-artifact-manifest.v1", "final_state_id": finalized["state_id"], "files": {name: sha((temp / name).read_bytes()) for name in files}}
        (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists(): shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_lifecycle_package(output, selection_package, checkpoint_package)


def inspect_lifecycle_package(package: Path, selection_package: Path, checkpoint_package: Path) -> dict[str, Any]:
    manifest = json.loads((package / "artifact_manifest.json").read_text())
    names = ("selected.json", "calibration-report.json", "calibrated.json", "test-report.json", "finalized.json", "status.json")
    if manifest.get("schema") != "worldmodel.evaluation-lifecycle-artifact-manifest.v1" or set(manifest.get("files", {})) != set(names): raise ContractValidationError("invalid lifecycle manifest")
    for name in names:
        if sha((package / name).read_bytes()) != manifest["files"][name]: raise ContractValidationError("lifecycle receipt mismatch")
    selected = initial_lifecycle(selection_package, checkpoint_package)
    if json.loads((package / "selected.json").read_text()) != selected: raise ContractValidationError("selected state mismatch")
    calibration = json.loads((package / "calibration-report.json").read_text()); calibrated = apply_calibration(selected, calibration)
    if json.loads((package / "calibrated.json").read_text()) != calibrated: raise ContractValidationError("calibrated state mismatch")
    test = json.loads((package / "test-report.json").read_text()); finalized = open_final_test(calibrated, calibrated["test_open_token"], test)
    if json.loads((package / "finalized.json").read_text()) != finalized or manifest["final_state_id"] != finalized["state_id"]: raise ContractValidationError("final state mismatch")
    status = json.loads((package / "status.json").read_text())
    expected = {"schema": "worldmodel.evaluation-lifecycle-status.v1", "fixture_only": True, "actual_checkpoint_selected": False, "actual_calibration_performed": False, "actual_final_test_opened": False, "weights_present": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    if status != expected: raise ContractValidationError("lifecycle status escalation")
    return {"selected": selected, "calibrated": calibrated, "finalized": finalized, "calibration_report": calibration, "test_report": test, "status": status}
