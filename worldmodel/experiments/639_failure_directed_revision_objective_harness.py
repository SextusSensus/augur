#!/usr/bin/env python3
"""Gate-1 failure-bound model-revision objective audit."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_failure_directed_revision_objective import (  # noqa: E402
    build_revision_objective,
    inspect_revision_objective,
    validate_objective,
)
from src.contracts import ContractValidationError  # noqa: E402

SOURCE = ROOT / "examples/round639_revision_objective/objective.json"
PACKAGE = ROOT / "packages/round-639-failure-directed-revision-objective"
EVIDENCE = {
    "seal": ROOT / "data/round-638-packaging-regression-seal-evidence.json",
    "verdict": ROOT / "data/round-638-lifecycle-subgroup-verdict-evidence.json",
    "long_horizon": ROOT / "data/round-638-long-horizon-metrics-evidence.json",
    "uncertainty": ROOT / "data/round-638-uncertainty-calibration-evidence.json",
    "counterfactual": ROOT / "data/round-638-counterfactual-effect-metrics-evidence.json",
}


def refused(fn: Callable[[], Any]) -> bool:
    try:
        fn()
    except (ContractValidationError, ValueError, KeyError, TypeError):
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    current = inspect_revision_objective(PACKAGE, SOURCE, EVIDENCE)
    objective = current["objective"]
    raw = json.loads(SOURCE.read_text())
    controls: dict[str, bool] = {}
    mutations: dict[str, dict[str, Any]] = {}

    value = copy.deepcopy(raw); value["predecessor"]["seal_evidence_identity"] = "0" * 64; mutations["predecessor_substitution_refused"] = value
    value = copy.deepcopy(raw); value["required_failures"].pop(); mutations["failure_omission_refused"] = value
    value = copy.deepcopy(raw); value["horizons"] = [1, 8]; mutations["horizon_omission_refused"] = value
    value = copy.deepcopy(raw); value["horizon_weights"] = [0.2, 0.3, 0.4]; mutations["unnormalized_horizon_weights_refused"] = value
    value = copy.deepcopy(raw); value["loss_terms"].pop("heteroscedastic_gaussian_nll"); mutations["proper_score_omission_refused"] = value
    value = copy.deepcopy(raw); value["loss_terms"]["relative_drift_hinge"]["maximum_ratios"]["1:8"] = 6.0; mutations["posthoc_drift_relaxation_refused"] = value
    value = copy.deepcopy(raw); value["constraints"]["sharpness_without_coverage_forbidden"] = False; mutations["sharpness_collapse_refused"] = value
    value = copy.deepcopy(raw); value["authority"]["training_permitted_in_repository"] = True; mutations["training_authority_refused"] = value
    value = copy.deepcopy(raw); value["authority"]["deployment_approved"] = True; mutations["deployment_authority_refused"] = value
    for name, value in mutations.items():
        controls[name] = refused(lambda value=value: validate_objective(value, EVIDENCE))

    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round639-revision-objective-") as directory:
        temp = Path(directory)
        first, second = temp / "first", temp / "second"
        build_revision_objective(SOURCE, EVIDENCE, first)
        build_revision_objective(SOURCE, EVIDENCE, second)
        names = sorted(p.relative_to(first) for p in first.rglob("*") if p.is_file())
        deterministic = all((first / name).read_bytes() == (second / name).read_bytes() == (PACKAGE / name).read_bytes() for name in names)
        damaged_evidence = dict(EVIDENCE)
        copied = temp / "verdict.json"
        copied.write_bytes(EVIDENCE["verdict"].read_bytes())
        changed = json.loads(copied.read_text()); changed["failed_subgroups"].pop(); copied.write_text(json.dumps(changed))
        damaged_evidence["verdict"] = copied
        controls["evidence_tamper_refused"] = refused(lambda: inspect_revision_objective(PACKAGE, SOURCE, damaged_evidence))
        for key, filename in (("objective_tamper_refused", "revision_objective.json"), ("manifest_tamper_refused", "artifact_manifest.json")):
            damaged = temp / key
            shutil.copytree(PACKAGE, damaged)
            (damaged / filename).write_bytes(b"bad")
            controls[key] = refused(lambda damaged=damaged: inspect_revision_objective(damaged, SOURCE, EVIDENCE))
        relocated = temp / "deep/path/relocated"
        relocated.parent.mkdir(parents=True)
        shutil.copytree(PACKAGE, relocated)
        controls["relocation_verified"] = inspect_revision_objective(relocated, SOURCE, EVIDENCE)["objective"] == objective

    checks = {
        "exact_round638_seal_and_metric_lineage": objective["predecessor"] == raw["predecessor"],
        "exact_three_failed_requirements_bound": objective["observed_failures"] == raw["required_failures"],
        "all_required_horizons_and_weights_bound": objective["horizons"] == [1, 4, 8] and abs(sum(objective["horizon_weights"]) - 1.0) < 1e-12,
        "absolute_state_and_event_losses_present": set(objective["formulas"]) >= {"state_huber", "event_binary_cross_entropy"},
        "proper_likelihood_prevents_zero_radius_solution": objective["constraints"]["proper_score_required"] and "heteroscedastic_gaussian_nll" in objective["formulas"],
        "relative_drift_regularizer_preserves_absolute_error": "relative_drift_hinge" in objective["formulas"] and "state_huber" in objective["formulas"],
        "selective_risk_ranking_is_samplewise": "error_i>error_j" in objective["formulas"]["selective_risk_pairwise_hinge"],
        "counterfactual_effect_preservation_present": "counterfactual_effect_mse" in objective["formulas"],
        "failure_horizon_and_weight_attacks_refused": all(controls[k] for k in ("failure_omission_refused", "horizon_omission_refused", "unnormalized_horizon_weights_refused")),
        "objective_weakening_attacks_refused": all(controls[k] for k in ("proper_score_omission_refused", "posthoc_drift_relaxation_refused", "sharpness_collapse_refused")),
        "predecessor_and_evidence_tampering_refused": controls["predecessor_substitution_refused"] and controls["evidence_tamper_refused"],
        "package_tampering_refused": controls["objective_tamper_refused"] and controls["manifest_tamper_refused"],
        "byte_deterministic_and_relocatable": deterministic and controls["relocation_verified"],
        "backend_remains_user_supplied": objective["optimization"]["backend"] == "user_supplied",
        "compile_only_zero_training_rows_and_steps": objective["compile_only"] and objective["optimizer_steps"] == 0 and objective["dataset_rows_consumed_for_training"] == 0,
        "no_training_hardware_deployment_or_actuation_authority": controls["training_authority_refused"] and controls["deployment_authority_refused"] and not any(objective[k] for k in ("actual_training_executed", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")),
    }
    checks = {key: bool(value) for key, value in checks.items()}
    if not all(checks.values()):
        raise AssertionError({key: value for key, value in checks.items() if not value})
    result = {
        "schema": "worldmodel.round639.failure-directed-revision-objective-evidence.v1",
        "status": "pass",
        "seal_gate": 1,
        "seal_gate_closed": True,
        "revision_objective_id": objective["revision_objective_id"],
        "required_failures": objective["required_failures"],
        "controls": controls,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "actual_training_executed": False,
        "optimizer_steps": 0,
        "dataset_rows_consumed_for_training": 0,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
