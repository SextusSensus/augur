"""Round 12 Gauntlet: configuration-only training, evaluation, and export."""

from __future__ import annotations

import hashlib
import inspect
import json
import runpy
import sys
import tempfile
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path: sys.path.insert(0, str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    ContractValidationError,
    load_dataset,
    load_embodiment_checkpoint,
    run_training_project,
    validate_training_configuration,
    validate_training_dataset,
)
from worldmodel.src.platform import _artifact_manifest  # noqa: E402

CONFIG_PATH = ROOT / "configs" / "round12_self_service.json"
PACKAGE = ROOT / "packages" / "round-12-transfer-v0_2"
EVIDENCE_PATH = ROOT / "data" / "round-12-self-service-training.json"
BASE_CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class CaseResult:
    name: str; passed: bool; evidence: dict[str, Any]; error: str | None = None


def _read(relative: str) -> Any:
    return json.loads((PACKAGE / relative).read_text(encoding="utf-8"))


def check_clean_cli_package() -> dict[str, Any]:
    required = {
        "model/weights.json", "contracts/observation_schema.json", "contracts/state_schema.json",
        "contracts/action_schema.json", "contracts/embodiment_schema.json",
        "configuration/resolved_training_config.json", "configuration/runtime_config.json",
        "configuration/normalization_statistics.json", "configuration/safety_envelope.json",
        "evidence/evaluation_report.json", "evidence/baseline_report.json",
        "evidence/failure_report.json", "evidence/validation_report.json", "evidence/MODEL_CARD.md",
        "runtime/INTEGRATION.md", "artifact_manifest.json",
    }
    actual = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob("*") if p.is_file()}
    assert required <= actual
    report = _read("evidence/evaluation_report.json"); runtime = _read("configuration/runtime_config.json")
    assert report["acceptance_passed"] and all(report["gates"].values())
    assert runtime["simulation_eligible"] is True and runtime["hardware_eligible"] is False
    schema = json.loads((ROOT / "schemas" / "training_project.schema.json").read_text())
    recipe = json.loads((ROOT / "recipes" / "structured_transfer_residual_ridge_v1.json").read_text())
    assert schema["$id"] == BASE_CONFIG["schema_version"]
    assert recipe["id"] == BASE_CONFIG["recipe"]["id"] and recipe["version"] == BASE_CONFIG["recipe"]["version"]
    return {"required_artifacts": len(required), "schema_and_recipe_versions_aligned": True, "evaluation_gates": report["gates"], "eligibility": {"simulation": True, "hardware": False}, "metrics": report["metrics"]}


def check_manifest_integrity_and_checkpoint() -> dict[str, Any]:
    recorded = _read("artifact_manifest.json"); computed = _artifact_manifest(PACKAGE)
    assert recorded == computed
    dataset = load_dataset(ROOT / "data" / "round-11-cross-embodiment-v0_2")
    checkpoint = load_embodiment_checkpoint(PACKAGE / "model" / "weights.json", expected_dataset_sha256=dataset.manifest.record_sha256)
    assert checkpoint.parameter_count == 50
    return {"manifest_files": len(recorded["files"]), "checkpoint_parameters": checkpoint.parameter_count, "dataset_lineage_verified": True}


def check_reproducible_library_path() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        temp = Path(temporary); config = json.loads(json.dumps(BASE_CONFIG))
        config["dataset"]["directory"] = str((ROOT / "data" / "round-11-cross-embodiment-v0_2").resolve())
        config["export"]["directory"] = "package"
        path = temp / "project.json"; path.write_text(json.dumps(config), encoding="utf-8")
        result = run_training_project(path)
        permanent_runtime = _read("configuration/runtime_config.json")
        reproduced_runtime = json.loads((result.package_directory / "configuration" / "runtime_config.json").read_text())
        assert result.run_id == permanent_runtime["run_id"] == reproduced_runtime["run_id"]
        assert (result.package_directory / "model" / "weights.json").read_bytes() == (PACKAGE / "model" / "weights.json").read_bytes()
        assert (result.package_directory / "evidence" / "evaluation_report.json").read_bytes() == (PACKAGE / "evidence" / "evaluation_report.json").read_bytes()
        return {"run_id": result.run_id, "path_independent_run_identity": True, "checkpoint_byte_identical": True, "evaluation_byte_identical": True}


def check_configuration_refusals() -> dict[str, Any]:
    variants = []
    bad = json.loads(json.dumps(BASE_CONFIG)); bad["mystery"] = 1; variants.append(bad)
    bad = json.loads(json.dumps(BASE_CONFIG)); bad["recipe"]["id"] = "arbitrary-code"; variants.append(bad)
    bad = json.loads(json.dumps(BASE_CONFIG)); bad["dataset"]["target_embodiment"] = "source-light"; variants.append(bad)
    bad = json.loads(json.dumps(BASE_CONFIG)); bad["export"]["overwrite"] = True; variants.append(bad)
    bad = json.loads(json.dumps(BASE_CONFIG)); bad["evaluation"]["workspace_bounds_m"] = [[1, 1], [-1, -1]]; variants.append(bad)
    rejected = 0
    for value in variants:
        try: validate_training_configuration(value)
        except ContractValidationError: rejected += 1
    assert rejected == len(variants)
    return {"invalid_configurations_rejected": rejected, "arbitrary_recipe_execution_supported": False}


def check_dataset_semantics_and_isolation() -> dict[str, Any]:
    replay = load_dataset(ROOT / "data" / "round-11-cross-embodiment-v0_2")
    report = validate_training_dataset(replay, ("source-light", "source-medium"), "target-heavy")
    source = inspect.getsource(run_training_project)
    assert 'steps_for(replay, "test", (target,))' in source
    assert 'steps_for(replay, "train", sources)' in source and 'steps_for(replay, "validation", sources)' in source
    try: validate_training_dataset(replay, ("source-light", "missing-robot"), "target-heavy")
    except ContractValidationError: missing_rejected = True
    else: missing_rejected = False
    assert missing_rejected
    return {**report, "target_test_excluded_from_fit_and_selection": True, "missing_embodiment_rejected": True}


def check_failed_gate_is_not_approved() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        temp = Path(temporary); config = json.loads(json.dumps(BASE_CONFIG))
        config["dataset"]["directory"] = str((ROOT / "data" / "round-11-cross-embodiment-v0_2").resolve())
        config["export"]["directory"] = "failed-package"
        config["evaluation"]["maximum_target_rmse_m"] = 0.0
        path = temp / "project.json"; path.write_text(json.dumps(config), encoding="utf-8")
        result = run_training_project(path)
        report = json.loads((result.package_directory / "evidence" / "evaluation_report.json").read_text())
        assert result.training_completed and result.evaluation_completed
        assert not result.acceptance_passed and not result.simulation_eligible and not result.restricted_hardware_eligible
        assert report["gates"]["target_rmse"] is False
        return {"training_completed": True, "evaluation_completed": True, "acceptance_passed": False, "simulation_eligible": False, "hardware_eligible": False, "failed_gate": "target_rmse"}


def check_overwrite_and_cli_shared_engine() -> dict[str, Any]:
    try: run_training_project(CONFIG_PATH)
    except ContractValidationError as error: overwrite_rejected = "already exists" in str(error)
    else: overwrite_rejected = False
    cli_source = (ROOT / "train.py").read_text(encoding="utf-8")
    assert overwrite_rejected and "run_training_project(args.config)" in cli_source
    return {"existing_export_rejected": True, "cli_uses_library_engine": True}


CASES: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("clean_cli_package", check_clean_cli_package), ("integrity", check_manifest_integrity_and_checkpoint),
    ("reproducibility", check_reproducible_library_path), ("configuration_refusals", check_configuration_refusals),
    ("dataset_isolation", check_dataset_semantics_and_isolation), ("failed_gate", check_failed_gate_is_not_approved),
    ("overwrite_and_cli", check_overwrite_and_cli_shared_engine),
)


def main() -> int:
    results = []
    for name, case in CASES:
        try: results.append(CaseResult(name, True, case()))
        except Exception as error: results.append(CaseResult(name, False, {}, f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload = {"round": 12, "experiment_id": "round-12-self-service-stage-a-v0.1", "passed": sum(r.passed for r in results), "total": len(results), "project_complete": False, "claim": "configuration-driven local training Stage A", "not_claimed": ["graphical no-code interface", "arbitrary external dataset conversion", "hardware deployment approval", "production readiness"], "cases": [r.__dict__ for r in results]}
    EVIDENCE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2)); return 0 if payload["passed"] == payload["total"] else 1


if __name__ == "__main__": raise SystemExit(main())
