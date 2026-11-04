"""Round 147: frozen-checkpoint evaluation on reserved off-grid transitions."""
from __future__ import annotations

import gc
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.regime_aware_equivariant_transition import from_dict, predict

CONFIG = ROOT / "configs" / "round147_reserved_off_grid_transition_validation.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R146 = module("r146_round147", "146_regime_aware_equivariant_transition_harness.py")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def output(config, key):
    return (CONFIG.parent / config["outputs"][key]).resolve()


def extract(population):
    cases, targets, contacts, baselines = [], [], [], []
    settings, frictions = [], []
    reflection_cases = []
    for row in population["rows"]:
        prior_contact, prior_impulse = False, 0.0
        for step_index, step in enumerate(row["transition_trace"]):
            pre, post = step["pre_state"], step["post_state"]
            case = {
                "robot_object_relative_m": (np.asarray(pre["robot_position_m"]) - np.asarray(pre["object_position_m"])).tolist(),
                "object_velocity_m_s": pre["object_velocity_m_s"],
                "action_velocity_m_s": step["action_vector_m_s"],
                "mechanism_fingerprint": row["mechanism_fingerprint"],
                "cone_friction": row["cone_friction"],
                "prior_contact": prior_contact,
                "prior_impulse_n_s": prior_impulse,
                "program_phase": step_index / 9.0,
                "duration_s": step["duration_s"],
                "orientation_sign": row["velocity_sign"],
                "object_side_m": row["initialization_request"]["object_side_m"],
                "pusher_radius_m": row["initialization_request"]["pusher_radius_m"],
            }
            displacement = np.asarray(post["object_position_m"]) - np.asarray(pre["object_position_m"])
            targets.append([*displacement, *post["object_velocity_m_s"], step["normal_impulse_n_s"]])
            velocity = np.asarray(pre["object_velocity_m_s"], dtype=float)
            baselines.append([*(velocity * step["duration_s"]), *velocity, 0.0])
            contacts.append(bool(step["contact_occurred"]))
            cases.append(case)
            settings.append(row["setting"])
            frictions.append(row["friction"])
            if len(reflection_cases) < 256 and row["velocity_sign"] == 1:
                reflection_cases.append(case)
            prior_contact = bool(step["contact_occurred"])
            prior_impulse = float(step["normal_impulse_n_s"])
    return {"cases": cases, "targets": np.asarray(targets), "contacts": np.asarray(contacts), "baselines": np.asarray(baselines), "settings": np.asarray(settings), "frictions": np.asarray(frictions), "reflection_cases": reflection_cases}


def metrics(target, prediction, low, high, probability, contact, baseline, truth, fit_prevalence):
    error, baseline_error = prediction - target, baseline - target
    inside = (target >= low - 1e-15) & (target <= high + 1e-15)
    truth = np.asarray(truth, dtype=bool)
    return {
        "transitions": len(target),
        "rmse": np.sqrt(np.mean(error**2, axis=0)).tolist(),
        "baseline_rmse": np.sqrt(np.mean(baseline_error**2, axis=0)).tolist(),
        "displacement_vector_rmse": float(np.sqrt(np.mean(np.sum(error[:, :2] ** 2, axis=1)))),
        "baseline_displacement_vector_rmse": float(np.sqrt(np.mean(np.sum(baseline_error[:, :2] ** 2, axis=1)))),
        "velocity_vector_rmse": float(np.sqrt(np.mean(np.sum(error[:, 2:4] ** 2, axis=1)))),
        "baseline_velocity_vector_rmse": float(np.sqrt(np.mean(np.sum(baseline_error[:, 2:4] ** 2, axis=1)))),
        "contact_brier": float(np.mean((probability - truth.astype(float)) ** 2)),
        "fit_prevalence_brier": float(np.mean((fit_prevalence - truth.astype(float)) ** 2)),
        "contact_precision": float(np.sum(contact & truth) / max(1, np.sum(contact))),
        "contact_recall": float(np.sum(contact & truth) / max(1, np.sum(truth))),
        "coordinate_coverage": inside.mean(axis=0).tolist(),
        "minimum_coordinate_coverage": float(inside.mean(axis=0).min()),
        "joint_coverage": float(np.all(inside, axis=1).mean()),
        "mean_width": np.mean(high - low, axis=0).tolist(),
    }


def main():
    config = load(CONFIG)
    immutable_paths = {
        "round146_checkpoint": resolve(config, "round146_checkpoint"),
        "round146_evidence": resolve(config, "round146_evidence"),
        "transition_model_source": resolve(config, "transition_model_source"),
        "generator": ROOT / "experiments" / "materialize_round147_reserved_off_grid.py",
    }
    before = {key: sha(path) for key, path in immutable_paths.items()}
    reproduction = load(output(config, "reproduction"))
    population_path = output(config, "population")
    population = load(population_path)
    data = extract(population)
    acknowledgements = population["initialization_acknowledgements"]
    del population
    gc.collect()
    checkpoint = load(resolve(config, "round146_checkpoint"))
    model = from_dict(checkpoint["model"])
    prediction, low, high, probability, contact, certified = predict(model, data["cases"])
    overall = metrics(data["targets"], prediction, low, high, probability, contact, data["baselines"], data["contacts"], config["fit_contact_prevalence"])
    groups = {}
    for setting in sorted(set(data["settings"])):
        for friction in config["reserved_frictions"]:
            mask = (data["settings"] == setting) & (data["frictions"] == friction)
            groups[f"{setting}-f{friction}"] = metrics(data["targets"][mask], prediction[mask], low[mask], high[mask], probability[mask], contact[mask], data["baselines"][mask], data["contacts"][mask], config["fit_contact_prevalence"])
    certified_target = data["targets"][certified, 4]
    certified_prediction = prediction[certified, 4]
    after = {key: sha(path) for key, path in immutable_paths.items()}
    expected_lineage = {"round146_checkpoint": config["expected_round146_checkpoint_sha256"], "round146_evidence": config["expected_round146_evidence_sha256"], "transition_model_source": config["expected_transition_model_source_sha256"], "generator": config["expected_generator_sha256"]}
    reflection = R146.reflection_audit(model, data["reflection_cases"])
    group_minimum = min(value["minimum_coordinate_coverage"] for value in groups.values())
    gates = {
        "exact_frozen_model_generator_lineage": before == after == expected_lineage and population_path.exists(),
        "complete_sealed_factorial_initializations": len(acknowledgements) == config["expected_programs"] and all(acknowledgements) and len(data["cases"]) == config["expected_transitions"] and set(data["frictions"]) == set(config["reserved_frictions"]),
        "exact_independent_population_reproduction": reproduction.get("exact_match") is True and reproduction.get("population_sha256") == reproduction.get("independent_sha256") == sha(population_path),
        "finite_dimensioned_transition_contract": np.isfinite(data["targets"]).all() and np.isfinite(prediction).all() and np.isfinite(low).all() and np.isfinite(high).all(),
        "exact_certified_zero_target_predicted_impulse": int(certified.sum()) > 0 and np.max(certified_target, initial=0.0) == np.max(certified_prediction, initial=0.0) == 0.0,
        "exact_prediction_interval_reflection_equivariance": max(reflection[key] for key in ("maximum_point_error", "maximum_low_error", "maximum_high_error", "contact_probability_error")) == 0.0 and reflection["contact_decision_mismatches"] == reflection["certificate_mismatches"] == 0,
        "sealed_marginal_group_coverage": overall["minimum_coordinate_coverage"] >= config["target_coverage"] and group_minimum >= config["minimum_group_coverage"],
        "better_than_frozen_baselines": overall["displacement_vector_rmse"] < overall["baseline_displacement_vector_rmse"] and overall["velocity_vector_rmse"] < overall["baseline_velocity_vector_rmse"] and overall["contact_brier"] <= overall["fit_prevalence_brier"],
        "strict_evaluation_only_isolation": before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round147-evidence/1.0", "round": 147, "title": "Reserved off-grid transition validation", "passed": passed, "project_complete": False, "gates": gates, "lineage": before,
        "population": {"programs": len(acknowledgements), "transitions": len(data["cases"]), "frictions": sorted(set(data["frictions"])), "groups": len(groups), "certified_noninteraction": int(certified.sum()), "population_sha256": sha(population_path)},
        "overall": overall, "by_solver_cone_friction": groups, "worst_group_minimum_coordinate_coverage": group_minimum, "reflection": reflection,
        "certificate": {"cases": int(certified.sum()), "maximum_target_impulse": float(np.max(certified_target, initial=0.0)), "maximum_predicted_impulse": float(np.max(certified_prediction, initial=0.0))},
        "reproducibility": reproduction,
        "audit": {"training_reads": 0, "calibration_reads": 0, "selection_reads": 0, "goal_reads": 0, "controller_executions": 0, "recursive_rollouts": 0, "checkpoint_unchanged": before["round146_checkpoint"] == after["round146_checkpoint"]},
        "accepted_claim": "one-step reserved off-grid transition authority" if passed else "no reserved off-grid transition authority",
        "limits": ["one-step off-grid transition only", "PyBullet solver family", "no recursive rollout, planning, control, or hardware authority"],
    }
    output(config, "evidence").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
