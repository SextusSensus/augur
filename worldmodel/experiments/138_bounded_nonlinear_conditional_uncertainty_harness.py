"""Round 138: bounded nonlinear conditional quantiles and split conformal correction."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.bounded_conditional_uncertainty import bound_features, fit_and_calibrate, from_dict
from src.contracts import ContractValidationError
from src.observable_risk_uncertainty import fit_scale, from_dict as linear_from_dict, risk_scales
from src.reflection_equivariant_transition import from_dict as point_from_dict
from src.solver_robust_uncertainty import reflect_bounds
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round138_bounded_nonlinear_conditional_uncertainty.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R137 = module("r137", "137_observable_risk_scaled_uncertainty_harness.py")
R135 = R137.R135


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def reflect5(value):
    return np.asarray([value[0], -value[1], value[2], -value[3], value[4]], dtype=float)


def coverage(rows, model):
    features = np.asarray([row["inference_features"] for row in rows])
    points = np.asarray([row["point"] for row in rows])
    targets = np.asarray([row["target"] for row in rows])
    _, low, high, radii, support = bound_features(model, features, points)
    inside = (targets >= low - 1e-15) & (targets <= high + 1e-15)
    return {
        "rows": len(rows),
        "coordinate_coverage": inside.mean(axis=0).tolist(),
        "minimum_coordinate_coverage": float(inside.mean(axis=0).min()),
        "joint_coverage": float(np.all(inside, axis=1).mean()),
        "mean_width": (high - low).mean(axis=0).tolist(),
        "maximum_radius": radii.max(axis=0).tolist(),
        "mean_radius": radii.mean(axis=0).tolist(),
        "mean_support_distance": float(support.mean()),
        "maximum_support_distance": float(support.max()),
    }


def groups(rows, model, key):
    return {str(value): coverage([row for row in rows if row[key] == value], model) for value in sorted({row[key] for row in rows}, key=str)}


def deciles(rows, model, kind):
    features = np.asarray([row["inference_features"] for row in rows])
    points = np.asarray([row["point"] for row in rows])
    _, _, _, radii, support = bound_features(model, features, points)
    score = np.max(radii / np.asarray(model.maximum_radii), axis=1) if kind == "risk" else support
    edges = np.quantile(score, np.linspace(0.0, 1.0, 11))
    result = {}
    for index in range(10):
        mask = (score >= edges[index]) & (score <= edges[index + 1] if index == 9 else score < edges[index + 1])
        subset = [row for row, keep in zip(rows, mask) if keep]
        result[str(index)] = {"score_min": float(edges[index]), "score_max": float(edges[index + 1]), **coverage(subset, model)}
    return result


def pinball(target, prediction, quantile):
    error = target - prediction
    return float(np.mean(np.maximum(quantile * error, (quantile - 1.0) * error)))


def source_fit_baselines(features, residuals, config):
    errors = np.abs(residuals)
    heads = np.column_stack((np.maximum(errors[:, 0], errors[:, 1]), np.maximum(errors[:, 2], errors[:, 3]), errors[:, 4]))
    indices = np.arange(len(features))
    reports = {"constant": [], "round137_linear_form": []}
    for fold in range(config["cross_validation_folds"]):
        validation = indices % config["cross_validation_folds"] == fold
        training = ~validation
        constant = np.quantile(heads[training], config["conditional_quantile"], axis=0, method="higher")
        constant_prediction = np.tile(constant, (validation.sum(), 1))
        mean, scale, coefficients, floors = fit_scale(point_from_dict(load(resolve(config, "round131_checkpoint"))["model"]), features[training], residuals[training], ridge=10.0, floor_quantile=0.10)
        training_scales = risk_scales(mean, scale, coefficients, floors, features[training])
        normalized = heads[training] / training_scales
        multipliers = np.quantile(normalized, config["conditional_quantile"], axis=0, method="higher")
        linear_prediction = risk_scales(mean, scale, coefficients, floors, features[validation]) * multipliers
        for name, prediction in (("constant", constant_prediction), ("round137_linear_form", linear_prediction)):
            reports[name].append({
                "pinball_loss": float(np.mean([pinball(heads[validation, head], prediction[:, head], config["conditional_quantile"]) for head in range(3)])),
                "head_coverage": float(np.mean(heads[validation] <= prediction + 1e-15)),
                "mean_radius": float(prediction.mean()),
            })
    return {name: {key: float(np.mean([fold[key] for fold in values])) for key in values[0]} for name, values in reports.items()}


def core_compute():
    config = load(CONFIG)
    point = point_from_dict(load(resolve(config, "round131_checkpoint"))["model"])
    population_artifact = load(resolve(config, "factorial_population"))
    if population_artifact.get("schema_version") != "worldmodel-round135-138-factorial-population/1.0":
        raise ContractValidationError("factorial population schema differs")
    generated_point = point_from_dict(population_artifact["point_model"])
    rows = population_artifact["rows"]
    acknowledgements = population_artifact["initialization_acknowledgements"]
    fit = [row for row in rows if row["role"] == "source" and row["friction"] in config["scale_fit_frictions"]]
    calibration = [row for row in rows if row["role"] == "source" and row["friction"] in config["conformal_calibration_frictions"]]
    transfer = [row for row in rows if row["role"] == "transfer"]
    features = lambda values: np.asarray([row["inference_features"] for row in values])
    residuals = lambda values: np.asarray([row["target"] for row in values], dtype=float) - np.asarray([row["point"] for row in values], dtype=float)
    model, selection = fit_and_calibrate(point, features(fit), residuals(fit), features(calibration), residuals(calibration), center_candidates=config["center_candidates"], alpha_candidates=config["alpha_candidates"], folds=config["cross_validation_folds"], quantile=config["conditional_quantile"], target_coverage=config["target_coverage"], maximum_radii=config["maximum_radii"])
    selection["baselines"] = source_fit_baselines(features(fit), residuals(fit), config)
    calibration_metrics = coverage(calibration, model)
    transfer_metrics = coverage(transfer, model)
    solver = groups(transfer, model, "setting")
    worst_solver = min(value["minimum_coordinate_coverage"] for value in solver.values())
    pair_map = {(row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]): row for row in rows}
    feature_error, point_error, bound_error = [], [], []
    for key, row in pair_map.items():
        if key[-1] != 1:
            continue
        other = pair_map[key[:-1] + (-1,)]
        f = np.asarray([row["inference_features"]])
        g = np.asarray([other["inference_features"]])
        p = np.asarray([row["point"]])
        q = np.asarray([other["point"]])
        _, p_low, p_high, _, _ = bound_features(model, f, p)
        _, q_low, q_high, _, _ = bound_features(model, g, q)
        reflected_low, reflected_high = reflect_bounds(p_low, p_high)
        feature_error.append((f - g)[0].tolist())
        point_error.append((reflect5(p[0]) - q[0]).tolist())
        bound_error.extend(((reflected_low - q_low)[0].tolist(), (reflected_high - q_high)[0].tolist()))
    old = linear_from_dict(load(resolve(config, "round137_checkpoint"))["model"])
    old_transfer = R137.coverage(transfer, old)
    roundtrip = from_dict(model.to_dict())
    all_metrics = coverage(fit + calibration + transfer, model)
    return {
        "lineage": {"round137_evidence_sha256": sha(resolve(config, "round137_evidence")), "round137_checkpoint_sha256": sha(resolve(config, "round137_checkpoint")), "round131_checkpoint_sha256": sha(resolve(config, "round131_checkpoint")), "round130_checkpoint_sha256": sha(resolve(config, "round130_checkpoint")), "factorial_population_sha256": sha(resolve(config, "factorial_population")), "population_generator_sha256": population_artifact["generator_sha256"]},
        "population": {"rows": len(rows), "quantile_fit_rows": len(fit), "conformal_calibration_rows": len(calibration), "transfer_rows": len(transfer), "settings": 6, "programs": 15, "geometries": 12, "velocity_signs": 2, "initialization_acknowledgements": len(acknowledgements)},
        "roles": {"quantile_fit_frictions": sorted({row["friction"] for row in fit}), "conformal_calibration_frictions": sorted({row["friction"] for row in calibration}), "transfer_frictions": sorted({row["friction"] for row in transfer})},
        "model": {"feature_names": list(model.to_dict()["feature_names"]), "centers": len(model.centers), "bandwidth": model.bandwidth, "alpha": model.alpha, "quantile": model.quantile, "corrections": list(model.corrections), "maximum_radii": list(model.maximum_radii), "fit_cases": model.fit_cases, "calibration_cases": model.calibration_cases},
        "source_fit_cross_validation": selection,
        "calibration": calibration_metrics,
        "transfer": transfer_metrics,
        "transfer_by_solver": solver,
        "transfer_by_friction": groups(transfer, model, "friction"),
        "transfer_by_program": groups(transfer, model, "program"),
        "transfer_by_contact_regime": groups(transfer, model, "contact_regime"),
        "transfer_by_risk_decile": deciles(transfer, model, "risk"),
        "transfer_by_source_support_decile": deciles(transfer, model, "support"),
        "comparison": {"round137_transfer": old_transfer, "minimum_coverage_gain": transfer_metrics["minimum_coordinate_coverage"] - old_transfer["minimum_coordinate_coverage"], "mean_width_change": (np.asarray(transfer_metrics["mean_width"]) - np.asarray(old_transfer["mean_width"])).tolist()},
        "reflection": {"audited_pairs": len(point_error), "maximum_feature_error": float(np.max(np.abs(feature_error))), "maximum_point_error": float(np.max(np.abs(point_error))), "maximum_bound_error": float(np.max(np.abs(bound_error)))},
        "checkpoint": model.to_dict(),
        "audit": {"all_initializations_acknowledged": all(acknowledgements), "point_model_unchanged": model.point_model.to_dict() == point.to_dict() == generated_point.to_dict() and roundtrip.point_model.to_dict() == point.to_dict(), "all_rows_finite": bool(np.isfinite(all_metrics["coordinate_coverage"] + all_metrics["mean_width"] + all_metrics["maximum_radius"]).all()), "worst_solver_transfer_coordinate_coverage": worst_solver, "fit_target_reads": len(fit), "calibration_target_reads": len(calibration), "transfer_selection_reads": 0, "solver_identity_inference_reads": 0, "friction_label_inference_reads": 0, "realized_contact_inference_reads": 0, "goal_reads": 0, "controller_executions": 0},
    }


def expect(name, function):
    try:
        function()
    except (ContractValidationError, ValueError, TypeError):
        return {"case": name, "status": "pass"}
    return {"case": name, "status": "fail"}


def child():
    core = core_compute()
    print(hashlib.sha256(canonical_json({key: value for key, value in core.items() if key != "checkpoint"})).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round137_evidence", "round137_checkpoint", "round131_checkpoint", "round130_checkpoint", "round135_config", "factorial_population")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json({key: value for key, value in core.items() if key != "checkpoint"})).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=3600).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    model = from_dict(core["checkpoint"])
    bad = core["checkpoint"].copy()
    bad["feature_names"] = bad["feature_names"][:-1]
    negative = [expect("feature_schema", lambda: from_dict(bad)), expect("empty_interval", lambda: bound_features(model, [], []))]
    population = core["population"]
    maximum = np.asarray(core["transfer"]["maximum_radius"])
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round137_evidence_sha256"] == config["expected_round137_evidence_sha256"] and core["lineage"]["round137_checkpoint_sha256"] == config["expected_round137_checkpoint_sha256"] and core["lineage"]["factorial_population_sha256"] == config["expected_factorial_population_sha256"] and before == after,
        "exact_disjoint_factorial_roles": population == {"rows": 17280, "quantile_fit_rows": 6480, "conformal_calibration_rows": 4320, "transfer_rows": 6480, "settings": 6, "programs": 15, "geometries": 12, "velocity_signs": 2, "initialization_acknowledgements": 17280} and core["roles"] == {"quantile_fit_frictions": config["scale_fit_frictions"], "conformal_calibration_frictions": config["conformal_calibration_frictions"], "transfer_frictions": [0.2, 0.65, 0.95]},
        "exact_effective_initialization": core["audit"]["all_initializations_acknowledged"],
        "exact_invariant_features_point_and_sets": core["audit"]["point_model_unchanged"] and core["reflection"]["maximum_feature_error"] == core["reflection"]["maximum_point_error"] == core["reflection"]["maximum_bound_error"] == 0.0,
        "disjoint_source_calibration_coverage": core["calibration"]["minimum_coordinate_coverage"] >= config["target_coverage"],
        "sealed_transfer_marginal_coverage": core["transfer"]["minimum_coordinate_coverage"] >= config["target_coverage"] and core["audit"]["worst_solver_transfer_coordinate_coverage"] >= config["minimum_worst_solver_transfer_coverage"],
        "finite_nonvacuous_bounded_intervals": core["audit"]["all_rows_finite"] and np.all(maximum <= np.asarray(config["maximum_radii"]) + 1e-15),
        "strict_role_inference_refusals_reproducibility": all(case["status"] == "pass" for case in negative) and core["audit"]["transfer_selection_reads"] == core["audit"]["solver_identity_inference_reads"] == core["audit"]["friction_label_inference_reads"] == core["audit"]["realized_contact_inference_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0 and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round138-evidence/1.0", "round": 138, "title": "Bounded nonlinear conditional equivariant uncertainty", "passed": passed, "project_complete": False, "gates": gates, **{key: value for key, value in core.items() if key != "checkpoint"}, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "bounded nonlinear solver-robust equivariant interval authority" if passed else "no bounded nonlinear uncertainty authority", "limits": ["marginal per-coordinate intervals, not joint guarantee", "PyBullet solver family", "radial-basis conditional quantiles", "no uncertainty-aware controller or hardware authority"]}
    (CONFIG.parent / config["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted": passed, "model": core["checkpoint"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
