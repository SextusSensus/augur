"""Compile a Round 638 failure-bound, backend-neutral model-revision objective."""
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

REQUIRED_FAILURES = [
    "long_horizon_drift",
    "h8_obstacle_uncertainty_sharpness",
    "h1_uncertainty_selective_risk",
]
LOSS_NAMES = {
    "state_huber",
    "event_binary_cross_entropy",
    "heteroscedastic_gaussian_nll",
    "relative_drift_hinge",
    "uncertainty_sharpness_hinge",
    "selective_risk_pairwise_hinge",
    "counterfactual_effect_mse",
}
TOP_FIELDS = {
    "schema", "predecessor", "required_failures", "horizons", "state_weights",
    "horizon_weights", "loss_terms", "constraints", "optimization", "authority",
}
PREDECESSOR_FIELDS = {
    "round", "seal_evidence_identity", "verdict_evidence_identity",
    "long_horizon_evidence_identity", "uncertainty_evidence_identity",
    "counterfactual_evidence_identity",
}
CONSTRAINTS = {
    "proper_score_required": True,
    "sharpness_without_coverage_forbidden": True,
    "all_required_horizons_must_be_present": True,
    "counterfactual_pairs_must_remain_complete": True,
    "post_test_objective_updates_permitted": False,
}
AUTHORITY = {
    "compile_only": True,
    "training_permitted_in_repository": False,
    "threshold_updates_permitted": False,
    "external_improvement_claimed": False,
    "hardware_dispatch_permitted": False,
    "deployment_approved": False,
    "physical_execution_authorized": False,
}
FORMULAS = {
    "state_huber": "sum_h w_h mean_j state_weight_j huber(pred_hj-target_hj;delta)",
    "event_binary_cross_entropy": "sum_h w_h [BCE(contact_h)+BCE(constraint_h)]",
    "heteroscedastic_gaussian_nll": "sum_h w_h mean_j [0.5*((error_hj/scale_h)^2+2*log(scale_h))]",
    "relative_drift_hinge": "sum_(i,j) max(0,rmse_j-ratio_ij*rmse_i)^2",
    "uncertainty_sharpness_hinge": "mean_i [max(0,total_radius_i-radius_max[h_i])^2+max(0,error_i-total_radius_i)^2], total_radius=epistemic_radius+RMS(aleatoric_scale)",
    "selective_risk_pairwise_hinge": "mean_(error_i>error_j) max(0,margin-(total_uncertainty_i-total_uncertainty_j))",
    "counterfactual_effect_mse": "mean_pairs ||(pred_a-pred_aprime)-(target_a-target_aprime)||_W^2",
}


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("revision-objective JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "revision-objective JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite_positive(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value)) and float(value) > 0


def validate_objective(raw: Mapping[str, Any], evidence_paths: Mapping[str, Path]) -> dict[str, Any]:
    _reject(not isinstance(raw, Mapping) or set(raw) != TOP_FIELDS, "revision-objective fields differ")
    _reject(raw.get("schema") != "worldmodel.failure-directed-revision-objective.v1", "revision-objective schema differs")
    predecessor = raw.get("predecessor")
    _reject(not isinstance(predecessor, Mapping) or set(predecessor) != PREDECESSOR_FIELDS or predecessor.get("round") != 638, "revision-objective predecessor differs")
    expected_evidence = {
        "seal": "seal_evidence_identity",
        "verdict": "verdict_evidence_identity",
        "long_horizon": "long_horizon_evidence_identity",
        "uncertainty": "uncertainty_evidence_identity",
        "counterfactual": "counterfactual_evidence_identity",
    }
    _reject(set(evidence_paths) != set(expected_evidence), "revision-objective evidence population differs")
    evidence: dict[str, dict[str, Any]] = {}
    for role, identity_field in expected_evidence.items():
        record = _load(Path(evidence_paths[role]))
        _reject(record.get("status") != "pass" or record.get("evidence_identity") != predecessor.get(identity_field), f"revision-objective {role} evidence differs")
        evidence[role] = record
    _reject(evidence["verdict"].get("verdict") != "request_model_revision", "revision-objective verdict differs")
    _reject(evidence["verdict"].get("failed_subgroups") != REQUIRED_FAILURES, "revision-objective failure evidence differs")
    _reject(raw.get("required_failures") != REQUIRED_FAILURES or raw.get("horizons") != [1, 4, 8], "revision-objective target coverage differs")
    for field, length in (("state_weights", 4), ("horizon_weights", 3)):
        values = raw.get(field)
        _reject(not isinstance(values, list) or len(values) != length or not all(_finite_positive(v) for v in values), f"revision-objective {field} differs")
    _reject(abs(sum(float(v) for v in raw["horizon_weights"]) - 1.0) > 1e-12, "revision-objective horizon weights are not normalized")
    losses = raw.get("loss_terms")
    _reject(not isinstance(losses, Mapping) or set(losses) != LOSS_NAMES, "revision-objective loss population differs")
    for name, term in losses.items():
        _reject(not isinstance(term, Mapping) or not _finite_positive(term.get("weight")), f"revision-objective {name} weight differs")
    _reject(set(losses["state_huber"]) != {"weight", "delta"} or not _finite_positive(losses["state_huber"]["delta"]), "state Huber semantics differ")
    bce = losses["event_binary_cross_entropy"]
    _reject(set(bce) != {"weight", "probability_epsilon"} or not _finite_positive(bce["probability_epsilon"]) or float(bce["probability_epsilon"]) >= 0.01, "event BCE semantics differ")
    nll = losses["heteroscedastic_gaussian_nll"]
    _reject(set(nll) != {"weight", "minimum_scale"} or not _finite_positive(nll["minimum_scale"]), "Gaussian NLL semantics differ")
    drift = losses["relative_drift_hinge"]
    _reject(set(drift) != {"weight", "maximum_ratios"} or drift["maximum_ratios"] != {"1:4": 3.0, "1:8": 4.0}, "drift regularizer differs")
    sharp = losses["uncertainty_sharpness_hinge"]
    _reject(set(sharp) != {"weight", "maximum_radius_by_horizon"} or sharp["maximum_radius_by_horizon"] != {"1": 0.08, "4": 0.14, "8": 0.2}, "sharpness regularizer differs")
    rank = losses["selective_risk_pairwise_hinge"]
    _reject(set(rank) != {"weight", "margin", "minimum_error_separation"} or not _finite_positive(rank["margin"]) or not _finite_positive(rank["minimum_error_separation"]), "selective-risk regularizer differs")
    _reject(set(losses["counterfactual_effect_mse"]) != {"weight"}, "counterfactual preservation differs")
    _reject(raw.get("constraints") != CONSTRAINTS, "revision-objective constraints differ")
    optimization = raw.get("optimization")
    _reject(not isinstance(optimization, Mapping) or set(optimization) != {"reduction", "gradient_clip_norm", "nonfinite_policy", "backend"}, "revision-objective optimization differs")
    _reject(optimization.get("reduction") != "causal_group_then_batch_mean" or optimization.get("nonfinite_policy") != "reject_batch" or optimization.get("backend") != "user_supplied" or not _finite_positive(optimization.get("gradient_clip_norm")), "revision-objective optimization semantics differ")
    _reject(raw.get("authority") != AUTHORITY, "revision-objective authority differs")
    return {"objective": dict(raw), "evidence": evidence}


def compile_revision_objective(raw: Mapping[str, Any], evidence_paths: Mapping[str, Path]) -> dict[str, Any]:
    validated = validate_objective(raw, evidence_paths)
    objective = validated["objective"]
    evidence = validated["evidence"]
    compiled = {
        "schema": "worldmodel.compiled-failure-directed-revision-objective.v1",
        "predecessor": objective["predecessor"],
        "required_failures": objective["required_failures"],
        "horizons": objective["horizons"],
        "state_weights": objective["state_weights"],
        "horizon_weights": objective["horizon_weights"],
        "loss_terms": objective["loss_terms"],
        "formulas": FORMULAS,
        "constraints": objective["constraints"],
        "optimization": objective["optimization"],
        "source_evidence_sha256": {role: _sha(Path(path)) for role, path in sorted(evidence_paths.items())},
        "observed_failures": evidence["verdict"]["failed_subgroups"],
        "fixture_verdict": evidence["verdict"]["verdict"],
        "compile_only": True,
        "actual_training_executed": False,
        "optimizer_steps": 0,
        "dataset_rows_consumed_for_training": 0,
        "external_improvement_demonstrated": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    compiled["revision_objective_id"] = hashlib.sha256(canonical(compiled)).hexdigest()
    return compiled


def build_revision_objective(source: Path, evidence_paths: Mapping[str, Path], output: Path) -> dict[str, Any]:
    compiled = compile_revision_objective(_load(source), evidence_paths)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory)
        (temp / "revision_objective.json").write_bytes(canonical(compiled))
        manifest = {
            "schema": "worldmodel.failure-directed-revision-objective-package.v1",
            "revision_objective_id": compiled["revision_objective_id"],
            "files": {"revision_objective.json": _sha(temp / "revision_objective.json")},
        }
        (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_revision_objective(output, source, evidence_paths)


def inspect_revision_objective(package: Path, source: Path, evidence_paths: Mapping[str, Path]) -> dict[str, Any]:
    manifest = _load(package / "artifact_manifest.json")
    compiled = _load(package / "revision_objective.json")
    names = {"revision_objective.json"}
    _reject(manifest.get("schema") != "worldmodel.failure-directed-revision-objective-package.v1" or set(manifest.get("files", {})) != names, "revision-objective package differs")
    _reject(any(_sha(package / name) != manifest["files"][name] for name in names), "revision-objective package hash differs")
    expected = compile_revision_objective(_load(source), evidence_paths)
    _reject(compiled != expected or manifest.get("revision_objective_id") != expected["revision_objective_id"], "revision-objective identity differs")
    return {"package": manifest, "objective": compiled}


__all__ = ["build_revision_objective", "compile_revision_objective", "inspect_revision_objective", "validate_objective"]
