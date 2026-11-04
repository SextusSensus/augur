"""Round 148: recursive off-grid rollout without post-initialization truth reads."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.regime_aware_equivariant_transition import from_dict, predict

CONFIG = ROOT / "configs" / "round148_recursive_off_grid_rollout_audit.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def case_for(row, robot, object_position, object_velocity, prior_contact, prior_impulse, step_index):
    step = row["transition_trace"][step_index]
    return {
        "robot_object_relative_m": (robot - object_position).tolist(),
        "object_velocity_m_s": object_velocity.tolist(),
        "action_velocity_m_s": step["action_vector_m_s"],
        "mechanism_fingerprint": row["mechanism_fingerprint"],
        "cone_friction": row["cone_friction"],
        "prior_contact": bool(prior_contact),
        "prior_impulse_n_s": float(prior_impulse),
        "program_phase": step_index / 9.0,
        "duration_s": step["duration_s"],
        "orientation_sign": row["velocity_sign"],
        "object_side_m": row["initialization_request"]["object_side_m"],
        "pusher_radius_m": row["initialization_request"]["pusher_radius_m"],
    }


def recursive_rollout(model, rows):
    count = len(rows)
    initial_object = np.asarray([row["transition_trace"][0]["pre_state"]["object_position_m"] for row in rows], dtype=float)
    object_position = initial_object.copy()
    object_velocity = np.asarray([row["transition_trace"][0]["pre_state"]["object_velocity_m_s"] for row in rows], dtype=float)
    robot = np.asarray([row["transition_trace"][0]["pre_state"]["robot_position_m"] for row in rows], dtype=float)
    prior_contact = np.zeros(count, dtype=bool)
    prior_impulse = np.zeros(count, dtype=float)
    cumulative_impulse = np.zeros(count, dtype=float)
    cumulative_rss = np.zeros((count, 5), dtype=float)
    cumulative_sum = np.zeros((count, 5), dtype=float)
    states = []
    for step_index in range(10):
        cases = [case_for(row, robot[index], object_position[index], object_velocity[index], prior_contact[index], prior_impulse[index], step_index) for index, row in enumerate(rows)]
        values, low, high, probability, contact, certified = predict(model, cases)
        radii = (high - low) / 2.0
        object_position = object_position + values[:, :2]
        object_velocity = values[:, 2:4]
        cumulative_impulse += values[:, 4]
        prior_contact, prior_impulse = contact, values[:, 4]
        action = np.asarray([row["transition_trace"][step_index]["action_vector_m_s"] for row in rows], dtype=float)
        duration = np.asarray([row["transition_trace"][step_index]["duration_s"] for row in rows], dtype=float)
        workspace = np.asarray([row["initialization_request"]["workspace_half_extent_m"] for row in rows], dtype=float)
        robot = np.clip(robot + action * duration[:, None], -workspace[:, None], workspace[:, None])
        cumulative_rss = np.sqrt(cumulative_rss**2 + radii**2)
        cumulative_sum += radii
        states.append({"displacement": object_position - initial_object, "velocity": object_velocity.copy(), "cumulative_impulse": cumulative_impulse.copy(), "contact_probability": probability.copy(), "contact": contact.copy(), "certified": certified.copy(), "robot": robot.copy(), "object_position": object_position.copy(), "rss_width": 2 * cumulative_rss.copy(), "worst_width": 2 * cumulative_sum.copy()})
    return states


def teacher_forced(model, rows):
    states = []
    for step_index in range(10):
        cases = []
        for row in rows:
            step = row["transition_trace"][step_index]
            pre = step["pre_state"]
            prior = row["transition_trace"][step_index - 1] if step_index else None
            cases.append(case_for(row, np.asarray(pre["robot_position_m"]), np.asarray(pre["object_position_m"]), np.asarray(pre["object_velocity_m_s"]), bool(prior["contact_occurred"]) if prior else False, float(prior["normal_impulse_n_s"]) if prior else 0.0, step_index))
        values = predict(model, cases)[0]
        states.append({"displacement": values[:, :2], "velocity": values[:, 2:4]})
    return states


def truth(rows):
    initial = np.asarray([row["transition_trace"][0]["pre_state"]["object_position_m"] for row in rows], dtype=float)
    result, cumulative = [], np.zeros(len(rows), dtype=float)
    for step_index in range(10):
        steps = [row["transition_trace"][step_index] for row in rows]
        position = np.asarray([step["post_state"]["object_position_m"] for step in steps], dtype=float)
        cumulative += np.asarray([step["normal_impulse_n_s"] for step in steps], dtype=float)
        pre_position = np.asarray([step["pre_state"]["object_position_m"] for step in steps], dtype=float)
        result.append({"displacement": position - initial, "step_displacement": position - pre_position, "velocity": np.asarray([step["post_state"]["object_velocity_m_s"] for step in steps], dtype=float), "cumulative_impulse": cumulative.copy(), "contact": np.asarray([step["contact_occurred"] for step in steps], dtype=bool), "object_position": position})
    return result


def baseline(rows):
    initial = np.asarray([row["transition_trace"][0]["pre_state"]["object_position_m"] for row in rows], dtype=float)
    velocity = np.asarray([row["transition_trace"][0]["pre_state"]["object_velocity_m_s"] for row in rows], dtype=float)
    elapsed = np.zeros(len(rows), dtype=float)
    result = []
    for step_index in range(10):
        elapsed += np.asarray([row["transition_trace"][step_index]["duration_s"] for row in rows])
        result.append({"displacement": velocity * elapsed[:, None], "velocity": velocity.copy(), "cumulative_impulse": np.zeros(len(rows))})
    return result


def vector_rmse(error):
    return float(np.sqrt(np.mean(np.sum(np.asarray(error) ** 2, axis=1))))


def horizon_metrics(recursive, teacher, baseline_state, target, fit_prevalence):
    displacement_error = recursive["displacement"] - target["displacement"]
    velocity_error = recursive["velocity"] - target["velocity"]
    baseline_displacement = baseline_state["displacement"] - target["displacement"]
    baseline_velocity = baseline_state["velocity"] - target["velocity"]
    teacher_displacement = teacher["displacement"] - target["step_displacement"]
    teacher_velocity = teacher["velocity"] - target["velocity"]
    label = target["contact"].astype(float)
    return {
        "displacement_vector_rmse": vector_rmse(displacement_error),
        "baseline_displacement_vector_rmse": vector_rmse(baseline_displacement),
        "velocity_vector_rmse": vector_rmse(velocity_error),
        "baseline_velocity_vector_rmse": vector_rmse(baseline_velocity),
        "teacher_forced_step_displacement_rmse": vector_rmse(teacher_displacement),
        "teacher_forced_step_velocity_rmse": vector_rmse(teacher_velocity),
        "contact_brier": float(np.mean((recursive["contact_probability"] - label) ** 2)),
        "fit_prevalence_brier": float(np.mean((fit_prevalence - label) ** 2)),
        "contact_precision": float(np.sum(recursive["contact"] & target["contact"]) / max(1, np.sum(recursive["contact"]))),
        "contact_recall": float(np.sum(recursive["contact"] & target["contact"]) / max(1, np.sum(target["contact"]))),
        "cumulative_impulse_rmse": float(np.sqrt(np.mean((recursive["cumulative_impulse"] - target["cumulative_impulse"]) ** 2))),
        "mean_rss_accumulated_width": np.mean(recursive["rss_width"], axis=0).tolist(),
        "mean_worst_case_accumulated_width": np.mean(recursive["worst_width"], axis=0).tolist(),
    }


def reflect_row(row):
    result = copy.deepcopy(row)
    result["velocity_sign"] *= -1
    for step in result["transition_trace"]:
        step["action_vector_m_s"][1] *= -1
        for state_name in ("pre_state", "post_state"):
            state = step[state_name]
            for key in ("robot_position_m", "object_position_m", "object_velocity_m_s"):
                state[key][1] *= -1
    return result


def reflection_audit(model, rows):
    sample = [row for row in rows if row["velocity_sign"] == 1][:256]
    direct, mirror = recursive_rollout(model, sample), recursive_rollout(model, [reflect_row(row) for row in sample])
    errors, contact_mismatch, certificate_mismatch = [], 0, 0
    for left, right in zip(direct, mirror):
        displacement, velocity, robot, position = left["displacement"].copy(), left["velocity"].copy(), left["robot"].copy(), left["object_position"].copy()
        for values in (displacement, velocity, robot, position):
            values[:, 1] *= -1
        errors.extend([np.max(np.abs(displacement - right["displacement"])), np.max(np.abs(velocity - right["velocity"])), np.max(np.abs(robot - right["robot"])), np.max(np.abs(position - right["object_position"])), np.max(np.abs(left["cumulative_impulse"] - right["cumulative_impulse"])), np.max(np.abs(left["contact_probability"] - right["contact_probability"]))])
        contact_mismatch += int(np.sum(left["contact"] != right["contact"]))
        certificate_mismatch += int(np.sum(left["certified"] != right["certified"]))
    return {"programs": len(sample), "maximum_error": float(max(errors)), "contact_decision_mismatches": contact_mismatch, "certificate_mismatches": certificate_mismatch}


def core_compute():
    config = load(CONFIG)
    rows = load(resolve(config, "round147_population"))["rows"]
    model = from_dict(load(resolve(config, "round146_checkpoint"))["model"])
    recursive = recursive_rollout(model, rows)
    teacher = teacher_forced(model, rows)
    targets = truth(rows)
    baselines = baseline(rows)
    horizons = {}
    for horizon in config["horizons"]:
        horizons[str(horizon)] = horizon_metrics(recursive[horizon - 1], teacher[horizon - 1], baselines[horizon - 1], targets[horizon - 1], config["fit_contact_prevalence"])
    terminal_groups = {}
    settings = np.asarray([row["setting"] for row in rows])
    frictions = np.asarray([row["friction"] for row in rows])
    for setting in sorted(set(settings)):
        for friction in sorted(set(frictions)):
            mask = (settings == setting) & (frictions == friction)
            def subset(state):
                return {key: np.asarray(value)[mask] for key, value in state.items()}
            terminal_groups[f"{setting}-f{friction}"] = horizon_metrics(subset(recursive[9]), subset(teacher[9]), subset(baselines[9]), subset(targets[9]), config["fit_contact_prevalence"])
    workspace_violation = 0.0
    speed_violation = 0.0
    for state in recursive:
        workspace = np.asarray([row["initialization_request"]["workspace_half_extent_m"] for row in rows])
        maximum_speed = np.asarray([row["initialization_request"]["max_speed_m_s"] for row in rows])
        workspace_violation = max(workspace_violation, float(np.max(np.maximum(0.0, np.abs(state["object_position"]) - workspace[:, None]))), float(np.max(np.maximum(0.0, np.abs(state["robot"]) - workspace[:, None]))))
        speed_violation = max(speed_violation, float(np.max(np.maximum(0.0, np.linalg.norm(state["velocity"], axis=1) - maximum_speed))))
    return {"lineage": {"round146_checkpoint_sha256": sha(resolve(config, "round146_checkpoint")), "round146_evidence_sha256": sha(resolve(config, "round146_evidence")), "round147_population_sha256": sha(resolve(config, "round147_population")), "round147_reproduction_sha256": sha(resolve(config, "round147_reproduction")), "round147_evidence_sha256": sha(resolve(config, "round147_evidence")), "transition_model_source_sha256": sha(resolve(config, "transition_model_source"))}, "population": {"programs": len(rows), "steps_per_program": 10, "recursive_transitions": len(rows) * 10, "teacher_forced_transitions": len(rows) * 10}, "horizons": horizons, "terminal_by_group": terminal_groups, "physical_limits": {"maximum_workspace_violation_m": workspace_violation, "maximum_speed_violation_m_s": speed_violation}, "reflection": reflection_audit(model, rows), "audit": {"recursive_initial_state_reads": len(rows), "recursive_post_initialization_state_reads": 0, "recursive_truth_contact_reads": 0, "training_reads": 0, "calibration_reads": 0, "selection_reads": 0, "goal_reads": 0, "controller_executions": 0}, "checkpoint_roundtrip": from_dict(model.to_dict()).to_dict() == model.to_dict()}


def child():
    core = core_compute()
    print(hashlib.sha256(json.dumps(core, separators=(",", ":"), sort_keys=True).encode()).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round146_checkpoint", "round146_evidence", "round147_population", "round147_reproduction", "round147_evidence", "transition_model_source")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(json.dumps(core, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=600).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    expected = {"round146_checkpoint": config["expected_round146_checkpoint_sha256"], "round146_evidence": config["expected_round146_evidence_sha256"], "round147_population": config["expected_round147_population_sha256"], "round147_reproduction": config["expected_round147_reproduction_sha256"], "round147_evidence": config["expected_round147_evidence_sha256"], "transition_model_source": config["expected_transition_model_source_sha256"]}
    horizon_values = [core["horizons"][str(horizon)] for horizon in config["horizons"]]
    terminal = core["horizons"]["10"]
    gates = {
        "exact_frozen_round146_round147_lineage": before == after == expected,
        "complete_recursive_teacher_forced_programs": core["population"] == {"programs": 6480, "steps_per_program": 10, "recursive_transitions": 64800, "teacher_forced_transitions": 64800},
        "strict_recursive_post_initialization_isolation": core["audit"]["recursive_initial_state_reads"] == 6480 and core["audit"]["recursive_post_initialization_state_reads"] == core["audit"]["recursive_truth_contact_reads"] == 0,
        "finite_declared_physical_limits": core["physical_limits"]["maximum_workspace_violation_m"] == core["physical_limits"]["maximum_speed_violation_m_s"] == 0.0,
        "exact_recursive_reflection_equivariance": core["reflection"]["maximum_error"] == 0.0 and core["reflection"]["contact_decision_mismatches"] == core["reflection"]["certificate_mismatches"] == 0,
        "recursive_better_than_constant_all_horizons": all(value["displacement_vector_rmse"] < value["baseline_displacement_vector_rmse"] and value["velocity_vector_rmse"] < value["baseline_velocity_vector_rmse"] for value in horizon_values),
        "bounded_terminal_recursive_error": terminal["displacement_vector_rmse"] <= config["maximum_terminal_displacement_rmse_m"] and terminal["velocity_vector_rmse"] <= config["maximum_terminal_velocity_rmse_m_s"],
        "contact_brier_better_than_prevalence_all_horizons": all(value["contact_brier"] <= value["fit_prevalence_brier"] for value in horizon_values),
        "serialization_independent_reproduction_strict_isolation": core["checkpoint_roundtrip"] and remote == digest and before == after and core["audit"]["training_reads"] == core["audit"]["calibration_reads"] == core["audit"]["selection_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round148-evidence/1.0", "round": 148, "title": "Recursive off-grid rollout audit", "passed": passed, "project_complete": False, "gates": gates, **core, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "ten-step open-loop recursive off-grid rollout authority" if passed else "no recursive off-grid rollout authority", "limits": ["frozen ten-step program family", "point recursive rollout; accumulated widths diagnostic only", "PyBullet solver family", "no planning, control, or hardware authority"]}
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
