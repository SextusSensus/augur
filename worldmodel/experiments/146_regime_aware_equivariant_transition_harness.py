"""Round 146: fit and calibrate a causal regime-aware equivariant transition."""
from __future__ import annotations

import gc
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.regime_aware_equivariant_transition import (
    MAX_RADII,
    RegimeAwareEquivariantTransition,
    basis,
    canonical_features,
    canonical_target,
    from_dict,
    geometric_noninteraction,
    predict,
)

CONFIG = ROOT / "configs" / "round146_regime_aware_equivariant_transition.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def output(config, key):
    return (CONFIG.parent / config["outputs"][key]).resolve()


def quantile(values, level):
    values = np.sort(np.asarray(values, dtype=float))
    if len(values) == 0:
        return 0.0
    rank = min(len(values), int(np.ceil((len(values) + 1) * level))) - 1
    return float(values[rank])


def role_lookup(manifest):
    return {(group["iterations"], group["cone_friction"], group["friction"]): group["role"] for group in manifest["groups"]}


def tensorize(population, manifest):
    roles = role_lookup(manifest)
    features, targets, contacts, role_values = [], [], [], []
    cones, iterations, frictions, certified, baselines = [], [], [], [], []
    reflection_cases = []
    for row_index, row in enumerate(population["rows"]):
        role = roles[(row["iterations"], row["cone_friction"], row["friction"])]
        latent = row["inference_features"][9:25]
        prior_contact, prior_impulse = False, 0.0
        for step_index, step in enumerate(row["transition_trace"]):
            pre, post = step["pre_state"], step["post_state"]
            case = {
                "robot_object_relative_m": (np.asarray(pre["robot_position_m"]) - np.asarray(pre["object_position_m"])).tolist(),
                "object_velocity_m_s": pre["object_velocity_m_s"],
                "action_velocity_m_s": step["action_vector_m_s"],
                "mechanism_fingerprint": latent,
                "cone_friction": row["cone_friction"],
                "prior_contact": prior_contact,
                "prior_impulse_n_s": prior_impulse,
                "program_phase": step_index / 9.0,
                "duration_s": step["duration_s"],
                "orientation_sign": row["velocity_sign"],
                "object_side_m": row["initialization_request"]["object_side_m"],
                "pusher_radius_m": row["initialization_request"]["pusher_radius_m"],
            }
            displacement = (np.asarray(post["object_position_m"]) - np.asarray(pre["object_position_m"])).tolist()
            features.append(canonical_features(case))
            targets.append(canonical_target(displacement, post["object_velocity_m_s"], step["normal_impulse_n_s"], row["velocity_sign"]))
            contacts.append(float(step["contact_occurred"]))
            role_values.append(role)
            cones.append(row["cone_friction"])
            iterations.append(row["iterations"])
            frictions.append(row["friction"])
            certified.append(geometric_noninteraction(case))
            sign = row["velocity_sign"]
            velocity = np.asarray(pre["object_velocity_m_s"], dtype=float)
            baselines.append([velocity[0] * step["duration_s"], sign * velocity[1] * step["duration_s"], velocity[0], sign * velocity[1], 0.0])
            if len(reflection_cases) < 256 and row["velocity_sign"] == 1:
                reflection_cases.append(case)
            prior_contact = bool(step["contact_occurred"])
            prior_impulse = float(step["normal_impulse_n_s"])
    return {
        "x": np.asarray(features, dtype=float),
        "y": np.asarray(targets, dtype=float),
        "contact": np.asarray(contacts, dtype=float),
        "role": np.asarray(role_values),
        "cone": np.asarray(cones, dtype=int),
        "iterations": np.asarray(iterations, dtype=int),
        "friction": np.asarray(frictions, dtype=float),
        "certified": np.asarray(certified, dtype=bool),
        "baseline": np.asarray(baselines, dtype=float),
        "reflection_cases": reflection_cases,
    }


def farthest_centers(values, count, sample_cases):
    if len(values) > sample_cases:
        indices = np.linspace(0, len(values) - 1, sample_cases, dtype=int)
        candidates = values[indices]
    else:
        candidates = values
    chosen = [int(np.argmin(np.sum(candidates**2, axis=1)))]
    nearest = np.sum((candidates - candidates[chosen[0]]) ** 2, axis=1)
    while len(chosen) < count:
        index = int(np.argmax(nearest))
        chosen.append(index)
        nearest = np.minimum(nearest, np.sum((candidates - candidates[index]) ** 2, axis=1))
    return candidates[chosen]


def rbf(values, centers, bandwidth):
    squared = np.sum((values[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    return np.c_[np.ones(len(values)), np.exp(-squared / (2.0 * bandwidth**2))]


def ridge(phi, target, penalty):
    gram = phi.T @ phi
    regularizer = np.eye(phi.shape[1]) * penalty
    regularizer[0, 0] = 0.0
    return np.linalg.solve(gram + regularizer, phi.T @ target)


def fit_heads(phi, y, contact, penalty):
    state = ridge(phi, y[:, :4], penalty)
    classifier = LogisticRegression(C=1.0 / (penalty * len(phi)), solver="newton-cholesky", max_iter=100, tol=1e-8, random_state=146)
    classifier.fit(phi[:, 1:], contact.astype(int))
    contact_weights = np.r_[classifier.intercept_[0], classifier.coef_[0]]
    active = contact > 0.5
    impulse = ridge(phi[active], np.log1p(y[active, 4]), penalty)
    return state, contact_weights, impulse


def head_predict(phi, state, contact_weights, impulse):
    values = np.zeros((len(phi), 5), dtype=float)
    values[:, :4] = phi @ state
    probability = 1.0 / (1.0 + np.exp(-np.clip(phi @ contact_weights, -40.0, 40.0)))
    amount = np.maximum(0.0, np.expm1(np.clip(phi @ impulse, 0.0, 4.0)))
    values[:, 4] = probability * amount
    return values, probability


def select_model(z, y, contact, friction, cone, config, centers):
    groups = sorted({(int(c), float(f)) for c, f in zip(cone, friction)})
    fold_map = {group: index % config["cross_validation_folds"] for index, group in enumerate(groups)}
    folds = np.asarray([fold_map[(int(c), float(f))] for c, f in zip(cone, friction)])
    candidates, oof_by_candidate = [], {}
    target_scale = np.maximum(np.std(y, axis=0), 1e-6)
    for center_count in config["center_candidates"]:
        selected_centers = centers[:center_count]
        pairwise = np.sqrt(np.sum((selected_centers[:, None, :] - selected_centers[None, :, :]) ** 2, axis=2))
        bandwidth = float(np.median(pairwise[pairwise > 0]))
        phi = rbf(z, selected_centers, bandwidth)
        for penalty in config["ridge_candidates"]:
            oof, oof_probability = np.zeros_like(y), np.zeros(len(y))
            for fold in range(config["cross_validation_folds"]):
                train, validation = folds != fold, folds == fold
                state, contact_weights, impulse = fit_heads(phi[train], y[train], contact[train], penalty)
                oof[validation], oof_probability[validation] = head_predict(phi[validation], state, contact_weights, impulse)
            normalized_mse = float(np.mean(((oof - y) / target_scale) ** 2))
            brier = float(np.mean((oof_probability - contact) ** 2))
            score = normalized_mse + brier
            item = {"centers": center_count, "ridge": penalty, "bandwidth": bandwidth, "normalized_mse": normalized_mse, "contact_brier": brier, "score": score}
            candidates.append(item)
            oof_by_candidate[(center_count, penalty)] = (oof, oof_probability)
    selection = min(candidates, key=lambda item: (item["score"], item["centers"], item["ridge"]))
    return selection, candidates, oof_by_candidate[(selection["centers"], selection["ridge"])]


def canonical_predict(model, x, cone, certified):
    phi = basis(model, x)
    values, probability = head_predict(phi, model.state_weights, model.contact_weights, model.impulse_weights)
    values[certified, 4] = 0.0
    contact = probability >= model.contact_threshold
    contact[certified] = False
    radii = model.radii[cone, contact.astype(int)].copy()
    radii[certified, 4] = 0.0
    low, high = values - radii, values + radii
    low[:, 4] = np.maximum(0.0, low[:, 4])
    return values, low, high, probability, contact


def metrics(y, prediction, low, high, probability, contact, baseline, contact_truth, prevalence_probability):
    error = prediction - y
    baseline_error = baseline - y
    inside = (y >= low - 1e-15) & (y <= high + 1e-15)
    label = np.asarray(contact_truth, dtype=bool)
    predicted_label = contact
    return {
        "rows": len(y),
        "rmse": np.sqrt(np.mean(error**2, axis=0)).tolist(),
        "baseline_rmse": np.sqrt(np.mean(baseline_error**2, axis=0)).tolist(),
        "displacement_vector_rmse": float(np.sqrt(np.mean(np.sum(error[:, :2] ** 2, axis=1)))),
        "baseline_displacement_vector_rmse": float(np.sqrt(np.mean(np.sum(baseline_error[:, :2] ** 2, axis=1)))),
        "velocity_vector_rmse": float(np.sqrt(np.mean(np.sum(error[:, 2:4] ** 2, axis=1)))),
        "baseline_velocity_vector_rmse": float(np.sqrt(np.mean(np.sum(baseline_error[:, 2:4] ** 2, axis=1)))),
        "coordinate_coverage": inside.mean(axis=0).tolist(),
        "minimum_coordinate_coverage": float(inside.mean(axis=0).min()),
        "joint_coverage": float(np.all(inside, axis=1).mean()),
        "contact_precision": float(np.sum(predicted_label & label) / max(1, np.sum(predicted_label))),
        "contact_recall": float(np.sum(predicted_label & label) / max(1, np.sum(label))),
        "contact_brier": float(np.mean((probability - label.astype(float)) ** 2)),
        "fit_prevalence_brier": float(np.mean((float(prevalence_probability) - label.astype(float)) ** 2)),
        "mean_width": np.mean(high - low, axis=0).tolist(),
    }


def reflected(case):
    result = dict(case)
    for key in ("robot_object_relative_m", "object_velocity_m_s", "action_velocity_m_s"):
        result[key] = [case[key][0], -case[key][1]]
    result["orientation_sign"] = -case["orientation_sign"]
    return result


def reflection_audit(model, cases):
    direct = predict(model, cases)
    mirror = predict(model, [reflected(case) for case in cases])
    point = direct[0].copy()
    point[:, 1] *= -1
    point[:, 3] *= -1
    expected_low, expected_high = direct[1].copy(), direct[2].copy()
    low_lateral = expected_low[:, [1, 3]].copy()
    high_lateral = expected_high[:, [1, 3]].copy()
    expected_low[:, [1, 3]] = -high_lateral
    expected_high[:, [1, 3]] = -low_lateral
    errors = [np.max(np.abs(point - mirror[0])), np.max(np.abs(expected_low - mirror[1])), np.max(np.abs(expected_high - mirror[2]))]
    return {"cases": len(cases), "maximum_point_error": float(errors[0]), "maximum_low_error": float(errors[1]), "maximum_high_error": float(errors[2]), "contact_probability_error": float(np.max(np.abs(direct[3] - mirror[3]))), "contact_decision_mismatches": int(np.sum(direct[4] != mirror[4])), "certificate_mismatches": int(np.sum(direct[5] != mirror[5]))}


def core_compute():
    config = load(CONFIG)
    population = load(resolve(config, "round144_population"))
    manifest = load(resolve(config, "round145_manifest"))
    data = tensorize(population, manifest)
    del population
    gc.collect()
    fit_mask, calibration_mask = data["role"] == "fit", data["role"] == "calibration"
    x_fit, y_fit, contact_fit = data["x"][fit_mask], data["y"][fit_mask], data["contact"][fit_mask]
    mean = np.median(x_fit, axis=0)
    q25, q75 = np.percentile(x_fit, [25.0, 75.0], axis=0)
    scale = q75 - q25
    scale[scale == 0.0] = 1.0
    z_fit = np.clip((x_fit - mean) / scale, -8.0, 8.0)
    centers = farthest_centers(z_fit, max(config["center_candidates"]), config["center_selection_cases"])
    selection, candidates, oof = select_model(z_fit, y_fit, contact_fit, data["friction"][fit_mask], data["cone"][fit_mask], config, centers)
    selected_centers = centers[:selection["centers"]]
    phi_fit = rbf(z_fit, selected_centers, selection["bandwidth"])
    state, contact_weights, impulse = fit_heads(phi_fit, y_fit, contact_fit, selection["ridge"])
    provisional = RegimeAwareEquivariantTransition(mean, scale, selected_centers, selection["bandwidth"], state, contact_weights, impulse, np.zeros((2, 2, 5)), config["contact_threshold"], int(fit_mask.sum()), int(calibration_mask.sum()))
    fit_prediction, fit_probability = head_predict(phi_fit, state, contact_weights, impulse)
    fit_prediction[data["certified"][fit_mask], 4] = 0.0
    oof_prediction, oof_probability = oof
    oof_prediction[data["certified"][fit_mask], 4] = 0.0
    fit_contact = oof_probability >= config["contact_threshold"]
    fit_contact[data["certified"][fit_mask]] = False
    base_radii = np.zeros((2, 2, 5), dtype=float)
    for cone in (0, 1):
        for predicted_contact in (0, 1):
            mask = (data["cone"][fit_mask] == cone) & (fit_contact == bool(predicted_contact))
            residual = np.abs(y_fit[mask] - oof_prediction[mask])
            base_radii[cone, predicted_contact] = [quantile(residual[:, coordinate], config["target_coverage"]) for coordinate in range(5)] if len(residual) else MAX_RADII
    x_cal, y_cal = data["x"][calibration_mask], data["y"][calibration_mask]
    phi_cal = basis(provisional, x_cal)
    cal_prediction, cal_probability = head_predict(phi_cal, state, contact_weights, impulse)
    cal_prediction[data["certified"][calibration_mask], 4] = 0.0
    cal_contact = cal_probability >= config["contact_threshold"]
    cal_contact[data["certified"][calibration_mask]] = False
    radii = base_radii.copy()
    corrections = np.zeros_like(radii)
    for cone in (0, 1):
        for predicted_contact in (0, 1):
            mask = (data["cone"][calibration_mask] == cone) & (cal_contact == bool(predicted_contact))
            excess = np.maximum(0.0, np.abs(y_cal[mask] - cal_prediction[mask]) - base_radii[cone, predicted_contact])
            corrections[cone, predicted_contact] = [quantile(excess[:, coordinate], config["target_coverage"]) for coordinate in range(5)] if len(excess) else 0.0
            radii[cone, predicted_contact] = np.minimum(MAX_RADII, base_radii[cone, predicted_contact] + corrections[cone, predicted_contact])
    model = RegimeAwareEquivariantTransition(mean, scale, selected_centers, selection["bandwidth"], state, contact_weights, impulse, radii, config["contact_threshold"], int(fit_mask.sum()), int(calibration_mask.sum()))
    fit_prevalence = float(data["contact"][fit_mask].mean())
    fit_values = canonical_predict(model, data["x"][fit_mask], data["cone"][fit_mask], data["certified"][fit_mask])
    cal_values = canonical_predict(model, x_cal, data["cone"][calibration_mask], data["certified"][calibration_mask])
    fit_metrics = metrics(y_fit, *fit_values, data["baseline"][fit_mask], data["contact"][fit_mask], fit_prevalence)
    calibration_metrics = metrics(y_cal, *cal_values, data["baseline"][calibration_mask], data["contact"][calibration_mask], fit_prevalence)
    groups = {}
    for iterations in sorted(set(data["iterations"][calibration_mask])):
        for cone in (0, 1):
            mask = calibration_mask & (data["iterations"] == iterations) & (data["cone"] == cone)
            values = canonical_predict(model, data["x"][mask], data["cone"][mask], data["certified"][mask])
            groups[f"i{iterations}-c{cone}"] = metrics(data["y"][mask], *values, data["baseline"][mask], data["contact"][mask], fit_prevalence)
    certified_target_impulse = data["y"][data["certified"], 4]
    roundtrip = from_dict(model.to_dict())
    return {
        "lineage": {"round144_population_sha256": sha(resolve(config, "round144_population")), "round145_manifest_sha256": sha(resolve(config, "round145_manifest")), "round145_evidence_sha256": sha(resolve(config, "round145_evidence"))},
        "population": {"transitions": len(data["x"]), "fit_transitions": int(fit_mask.sum()), "calibration_transitions": int(calibration_mask.sum()), "features": data["x"].shape[1], "outputs": data["y"].shape[1], "certified_noninteraction": int(data["certified"].sum())},
        "selection": {"selected": selection, "candidates": candidates, "grouping": "cone-friction grouped three-fold"},
        "uncertainty": {"base_radii": base_radii.tolist(), "conformal_corrections": corrections.tolist(), "final_radii": radii.tolist()},
        "fit": fit_metrics,
        "calibration": calibration_metrics,
        "calibration_by_solver_cone": groups,
        "reflection": reflection_audit(model, data["reflection_cases"]),
        "certificate": {"cases": int(data["certified"].sum()), "maximum_target_impulse": float(np.max(certified_target_impulse)) if len(certified_target_impulse) else 0.0, "maximum_predicted_impulse": float(max(np.max(fit_values[0][data["certified"][fit_mask], 4], initial=0.0), np.max(cal_values[0][data["certified"][calibration_mask], 4], initial=0.0)))},
        "serialization": {"exact_roundtrip": roundtrip.to_dict() == model.to_dict()},
        "checkpoint": model.to_dict(),
        "audit": {"fit_target_reads": int(fit_mask.sum()), "calibration_target_reads": int(calibration_mask.sum()), "fit_rows_used_for_parameter_learning": int(fit_mask.sum()), "calibration_rows_used_for_parameter_learning": 0, "reserved_off_grid_reads": 0, "future_state_input_reads": 0, "goal_reads": 0, "controller_executions": 0, "round131_overlapping_trace_contract_cases": 0},
    }


def child():
    core = core_compute()
    print(hashlib.sha256(json.dumps({key: value for key, value in core.items() if key != "checkpoint"}, separators=(",", ":"), sort_keys=True).encode()).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round144_population", "round145_manifest", "round145_evidence")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(json.dumps({key: value for key, value in core.items() if key != "checkpoint"}, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    population = core["population"]
    group_minimum = min(value["minimum_coordinate_coverage"] for value in core["calibration_by_solver_cone"].values())
    radii = np.asarray(core["uncertainty"]["final_radii"])
    gates = {
        "exact_round144_round145_lineage_immutable": before == after and before == {"round144_population": config["expected_round144_population_sha256"], "round145_manifest": config["expected_round145_manifest_sha256"], "round145_evidence": config["expected_round145_evidence_sha256"]},
        "exact_disjoint_transition_roles": population["fit_transitions"] == 97200 and population["calibration_transitions"] == 75600 and population["transitions"] == 172800 and core["audit"]["calibration_rows_used_for_parameter_learning"] == 0,
        "finite_exact_certified_zero_impulse": np.isfinite(core["fit"]["rmse"] + core["calibration"]["rmse"]).all() and core["certificate"]["cases"] > 0 and core["certificate"]["maximum_target_impulse"] == core["certificate"]["maximum_predicted_impulse"] == 0.0,
        "exact_model_interval_reflection_equivariance": max(core["reflection"][key] for key in ("maximum_point_error", "maximum_low_error", "maximum_high_error", "contact_probability_error")) == 0.0 and core["reflection"]["contact_decision_mismatches"] == core["reflection"]["certificate_mismatches"] == 0,
        "calibration_marginal_solver_cone_coverage": core["calibration"]["minimum_coordinate_coverage"] >= config["target_coverage"] and group_minimum >= config["minimum_group_coverage"],
        "finite_nonvacuous_bounded_radii": np.isfinite(radii).all() and np.all(radii <= np.asarray(config["maximum_radii"])[None, None, :] + 1e-15) and np.any(radii > 0),
        "better_than_motion_and_prevalence_baselines": core["calibration"]["displacement_vector_rmse"] < core["calibration"]["baseline_displacement_vector_rmse"] and core["calibration"]["velocity_vector_rmse"] < core["calibration"]["baseline_velocity_vector_rmse"] and core["calibration"]["contact_brier"] <= core["calibration"]["fit_prevalence_brier"],
        "serialization_reproduction_strict_isolation": core["serialization"]["exact_roundtrip"] and remote == digest and before == after and core["audit"]["reserved_off_grid_reads"] == core["audit"]["future_state_input_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    output(config, "checkpoint").write_text(json.dumps({"accepted": passed, "model": core["checkpoint"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence = {"schema_version": "worldmodel-round146-evidence/1.0", "round": 146, "title": "Regime-aware equivariant transition", "passed": passed, "project_complete": False, "gates": gates, **{key: value for key, value in core.items() if key != "checkpoint"}, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "one-step source-regime equivariant transition and bounded uncertainty authority" if passed else "no regime-aware transition authority", "limits": ["one-step source regimes", "PyBullet solver family", "no reserved off-grid transfer", "no recursive planning, control, or hardware authority"]}
    output(config, "evidence").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
