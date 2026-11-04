"""Round 315 sealed adaptive rotational model-mismatch audit."""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location(
    "r314", ROOT / "experiments" / "314_corrected_acceleration_reacquisition_harness.py"
)
r314 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r314)
r313 = r314.r
r299 = r313.r.r.r.r
helpers = r299.x.r.h
world_helpers = helpers.h

from src.adaptive_rotational_model_monitor import (  # noqa: E402
    initialize_adaptive_rotational_model_monitor,
    update_adaptive_rotational_model_monitor,
)
from src.certified_rotating_ellipsoid_feedback import (  # noqa: E402
    certify_rotating_ellipsoid_robust_feedback,
    rotation_exponential,
)
from src.contracts import ContractValidationError  # noqa: E402
from src.sealed_evaluation import canonical  # noqa: E402

DT = 0.05
AXES = np.array([0.04, 0.02, 0.01])


def angle_law(kind, k):
    t = k * DT
    if kind == "zero":
        return 0.0
    if kind == "velocity":
        return 0.3 * t
    if kind == "acceleration":
        return 0.5 * 0.4 * t * t
    if kind == "jerk":
        return 0.5 * 0.4 * t * t + (0.0 if k < 7 else 0.08 * (k - 6) ** 2)
    raise ValueError(kind)


def extent(obstacle_id, angle, frame=np.eye(3), missed=0):
    orientation = rotation_exponential(np.array([0.0, 0.0, angle]))
    tensor = orientation @ np.diag(AXES**2) @ orientation.T
    return {
        "obstacle_id": obstacle_id,
        "extent_tensor_world": frame @ tensor @ frame.T,
        "extent_log_variance": 1e-10,
        "missed_steps": missed,
    }


def run(kind, steps, frame=np.eye(3), reverse=False, missing=(), mismatch_process_std=2.0):
    state = initialize_adaptive_rotational_model_monitor()
    history = []
    for k in range(steps):
        beliefs = [] if k in missing else [
            extent("A", angle_law(kind, k), frame),
            extent("B", 0.5 * angle_law(kind, k), frame),
        ]
        if reverse:
            beliefs.reverse()
        state = update_adaptive_rotational_model_monitor(
            state,
            (k + 1) * DT,
            beliefs,
            mismatch_sigma=4.0,
            absolute_residual_floor=0.01,
            recovery_dwell_steps=3,
            model_dwell_steps=2,
            mismatch_process_std=mismatch_process_std,
            angular_acceleration_process_std=0.05,
            relative_axis_gap=0.15,
            angular_process_std=0.02,
            maximum_missed_steps=3,
        )
        history.append(copy.deepcopy(state))
    return state, history


def safety_fixture(mismatch_state):
    world, _, _ = world_helpers.run()
    position = world["observed_world"]["temporal_world"]["bodies"][0]["pose"]["position"]
    state = mismatch_state["model_states"]["A"]
    common = {
        "obstacle_id": "mismatch-turn",
        "body_index": 0,
        "center_world": position + np.array([0.0, 0.023, 0.0]),
        "velocity_world": np.zeros(3),
        "center_covariance": np.zeros((3, 3)),
        "velocity_covariance": np.zeros((3, 3)),
        "orientation_world": state["orientation_world"],
        "semi_axes_mean": state["semi_axes_mean"],
        "angular_velocity_world": state["angular_velocity_world"],
        "angular_velocity_covariance": state["angular_velocity_covariance"],
        "angular_acceleration_world": state["angular_acceleration_world"],
        "angular_acceleration_covariance": state["angular_acceleration_covariance"],
    }
    nominal = {**common, "semi_axes_std": np.zeros(3)}
    hausdorff = 2 * float(np.max(state["semi_axes_mean"])) * np.sin(
        min(np.pi, state["reachable_angle_inflation"]) / 2
    )
    conservative = {**common, "semi_axes_std": np.ones(3) * hausdorff / 3.0}
    scenarios = [helpers.scenario(0.5, "low", 0.5), helpers.scenario(2.0, "high", 0.5)]
    args = (
        world,
        scenarios,
        helpers.actions(),
        np.zeros((1, 3)),
        DT,
        30,
        10,
        r299.RHO,
        r299.EPSILON,
        r299.METRIC,
        [0.0],
    )
    nominal_result = certify_rotating_ellipsoid_robust_feedback(*args, [nominal], 0.0, 96)
    conservative_result = certify_rotating_ellipsoid_robust_feedback(*args, [conservative], 0.0, 96)
    relative_at_ninety = np.array([0.0, -0.023, 0.0])
    ninety = rotation_exponential(np.array([0.0, 0.0, np.pi / 2]))
    metric = ninety @ np.diag(1 / state["semi_axes_mean"] ** 2) @ ninety.T
    actual_ninety_quadratic = float(relative_at_ninety @ metric @ relative_at_ninety)
    return nominal_result, conservative_result, hausdorff, actual_ninety_quadratic


def main():
    prior_path = ROOT / "data" / "round-314-corrected-angular-acceleration.json"
    prior_bytes = prior_path.read_bytes()
    prior = json.loads(prior_bytes)
    zero, zero_history = run("zero", 10)
    velocity, velocity_history = run("velocity", 10)
    acceleration, acceleration_history = run("acceleration", 12)
    jerk, jerk_history = run("jerk", 14, mismatch_process_std=10.0)
    reverse, _ = run("jerk", 14, reverse=True, mismatch_process_std=10.0)
    frame_rotation = world_helpers.rot(31501)
    frame, frame_history = run("jerk", 14, frame=frame_rotation, mismatch_process_std=10.0)
    occluded, occluded_history = run("jerk", 12, missing=(8, 9), mismatch_process_std=10.0)

    mismatch_indices = [
        k for k, item in enumerate(jerk_history) if item["model_states"]["A"]["mismatch_active"]
    ]
    first_mismatch = mismatch_indices[0]
    mismatch_state = jerk_history[first_mismatch]
    nominal, conservative, hausdorff, actual_ninety_quadratic = safety_fixture(mismatch_state)
    mismatch_inflation = mismatch_state["model_states"]["A"]["reachable_angle_inflation"]
    nominal_before = jerk_history[first_mismatch - 1]["model_states"]["A"]["reachable_angle_inflation"]

    recovered = [
        (k, item["model_states"]["A"])
        for k, item in enumerate(jerk_history)
        if item["model_states"]["A"]["status"] == "rotational_model_recovered"
    ]
    recovery_index, recovery_state = recovered[0]
    recovery_dwell_exact = (
        recovery_state["recovery_inlier_streak"] == 3
        and all(jerk_history[k]["model_states"]["A"]["mismatch_active"] for k in range(recovery_index - 2, recovery_index))
    )

    replay_exact = all(
        np.array_equal(
            jerk["model_states"][name]["angular_acceleration_world"],
            reverse["model_states"][name]["angular_acceleration_world"],
        )
        and jerk["model_states"][name]["selected_model"] == reverse["model_states"][name]["selected_model"]
        for name in ("A", "B")
    )
    frame_vector_error = max(
        np.max(
            np.abs(
                frame["model_states"][name]["angular_velocity_world"]
                - frame_rotation @ jerk["model_states"][name]["angular_velocity_world"]
            )
        )
        for name in ("A", "B")
    )
    frame_scalar_error = max(
        abs(
            frame_history[k]["model_states"][name]["reachable_angle_inflation"]
            - jerk_history[k]["model_states"][name]["reachable_angle_inflation"]
        )
        for k in range(14)
        for name in ("A", "B")
    )

    retired = copy.deepcopy(jerk)
    for j in range(4):
        retired = update_adaptive_rotational_model_monitor(
            retired,
            (14 + j + 1) * DT,
            [],
            mismatch_process_std=10.0,
            angular_acceleration_process_std=0.05,
            relative_axis_gap=0.15,
            angular_process_std=0.02,
            maximum_missed_steps=3,
        )
    malformed = 0
    for kwargs in ({"mismatch_sigma": -1.0}, {"recovery_dwell_steps": 0}):
        try:
            update_adaptive_rotational_model_monitor(
                initialize_adaptive_rotational_model_monitor(), 0.1, [], **kwargs
            )
        except ContractValidationError:
            malformed += 1

    source_hash = hashlib.sha256(
        (ROOT / "src" / "adaptive_rotational_model_monitor.py").read_bytes()
    ).hexdigest()
    nongranting = all(
        not value["authority"]["execution_authorized"]
        for population in (zero, velocity, acceleration, jerk, frame, occluded)
        for value in population["model_states"].values()
    ) and not conservative["authority"]["execution_authorized"]

    gates = [
        ("round314_positive_evidence_is_preserved", prior["result"] == "PASS" and prior["summary"]["gates_passed"] == 10),
        ("malformed_adaptive_monitor_contracts_are_rejected", malformed == 2),
        ("zero_velocity_and_acceleration_models_reduce_exactly", zero["model_states"]["A"]["selected_model"] == "constant_orientation" and velocity["model_states"]["A"]["selected_model"] == "constant_velocity" and acceleration["model_states"]["A"]["selected_model"] == "constant_acceleration"),
        ("unseen_jerk_triggers_explicit_model_mismatch", first_mismatch == 7 and mismatch_state["model_states"]["A"]["normalized_constant_acceleration_innovation"] > 4.0),
        ("mismatch_precedes_nominally_unsafe_proposal_and_conservative_abstention", actual_ninety_quadratic < 1.0 and nominal["selected_action"] is not None and conservative["selected_action"] is None),
        ("mismatch_reachable_angle_inflates_conservatively", mismatch_inflation > nominal_before and hausdorff > 0.0),
        ("recovery_requires_exact_declared_inlier_dwell", recovery_dwell_exact),
        ("replay_and_global_frame_covariance_hold", replay_exact and frame_vector_error <= 1e-10 and frame_scalar_error <= 1e-10),
        ("occlusion_preserves_mismatch_and_retirement_is_exact", occluded_history[8]["model_states"]["A"]["status"] == "predicted_model_during_occlusion" and occluded_history[8]["model_states"]["A"]["mismatch_active"] and not retired["model_states"] and len(retired["retired_track_ids"]) == 2),
        ("sources_evidence_and_all_outputs_remain_nongranting", len(source_hash) == 64 and len(hashlib.sha256(prior_bytes).hexdigest()) == 64 and nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 315,
        "title": "Adaptive SO(3) rotational model-mismatch monitoring",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "first_mismatch_step": first_mismatch,
            "first_mismatch_normalized_innovation": mismatch_state["model_states"]["A"]["normalized_constant_acceleration_innovation"],
            "mismatch_reachable_angle_inflation": mismatch_inflation,
            "mismatch_hausdorff_inflation": hausdorff,
            "recovery_step": recovery_index,
            "actual_ninety_degree_quadratic": actual_ninety_quadratic,
            "nominal_collision_status": nominal["status"],
            "conservative_collision_status": conservative["status"],
            "frame_vector_error": frame_vector_error,
            "frame_scalar_error": frame_scalar_error,
            "monitor_source_sha256": source_hash,
            "round314_evidence_sha256": hashlib.sha256(prior_bytes).hexdigest(),
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "An SO(3) innovation monitor selects declared low-order rotational models, detects an unseen jerk regime, inflates the reachable orientation set, and recovers only after a dwell period.",
            "not_demonstrated": "Arbitrary dynamics, calibrated real-sensor residuals, partial views, deformable objects, hardware safety, or authority.",
        },
    }
    (ROOT / "data" / "round-315-adaptive-rotational-model-mismatch.json").write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
