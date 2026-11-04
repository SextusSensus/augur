"""Round 314 sealed acceleration reacquisition and collision correction."""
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
    "r313", ROOT / "experiments" / "313_angular_acceleration_beliefs_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

from src.certified_rotating_ellipsoid_feedback import (  # noqa: E402
    certify_rotating_ellipsoid_robust_feedback,
    rotation_exponential,
)
from src.extent_angular_acceleration_estimator import (  # noqa: E402
    initialize_extent_angular_acceleration_estimator,
    update_extent_angular_acceleration_estimator,
)
from src.sealed_evaluation import canonical  # noqa: E402


def main():
    prior_path = ROOT / "data" / "round-313-angular-acceleration-beliefs.json"
    prior_bytes = prior_path.read_bytes()
    prior = json.loads(prior_bytes)
    base, history = r.run()
    reverse, _ = r.run(reverse=True)
    rotation = r.r.r.r.r.x.r.h.h.rot(31399)
    frame, _ = r.run(rotation)
    states = base["acceleration_states"]

    alpha_error = max(
        np.linalg.norm(states[name]["angular_acceleration_world"] - r.ALPHA[name])
        for name in ("A", "B")
    )
    omega_error = max(
        np.linalg.norm(
            states[name]["angular_velocity_world"]
            - r.ALPHA[name] * ((r.STEPS - 1) * r.DT)
        )
        for name in ("A", "B")
    )
    statuses = [history[k]["acceleration_states"]["A"]["status"] for k in range(3)]
    reacquisition = history[14]["acceleration_states"]["A"]
    covariance_grew = np.trace(reacquisition["angular_acceleration_covariance"]) >= np.trace(
        history[13]["acceleration_states"]["A"]["angular_acceleration_covariance"]
    )
    covariance_contracted = all(
        np.trace(history[15]["acceleration_states"][name]["angular_acceleration_covariance"])
        < np.trace(history[14]["acceleration_states"][name]["angular_acceleration_covariance"])
        for name in ("A", "B")
    )
    replay = all(
        np.array_equal(
            states[name]["angular_acceleration_world"],
            reverse["acceleration_states"][name]["angular_acceleration_world"],
        )
        for name in ("A", "B")
    )
    frame_alpha = max(
        np.max(
            np.abs(
                frame["acceleration_states"][name]["angular_acceleration_world"]
                - rotation @ states[name]["angular_acceleration_world"]
            )
        )
        for name in ("A", "B")
    )
    frame_omega = max(
        np.max(
            np.abs(
                frame["acceleration_states"][name]["angular_velocity_world"]
                - rotation @ states[name]["angular_velocity_world"]
            )
        )
        for name in ("A", "B")
    )
    continuity = max(
        float(
            np.arccos(
                np.clip(
                    (
                        np.trace(
                            history[k - 1]["acceleration_states"][name]["orientation_world"].T
                            @ history[k]["acceleration_states"][name]["orientation_world"]
                        )
                        - 1
                    )
                    / 2,
                    -1,
                    1,
                )
            )
        )
        for k in range(1, r.STEPS)
        for name in ("A", "B")
        if name in history[k - 1]["acceleration_states"]
        and name in history[k]["acceleration_states"]
    )

    world, _, _ = r.r.r.r.r.x.r.h.h.run()
    body_position = world["observed_world"]["temporal_world"]["bodies"][0]["pose"]["position"]
    dt = 0.01
    omega0 = np.array([0.0, 0.0, 80.0])
    alpha = np.array([0.0, 0.0, 14000.0])
    axes = np.array([0.04, 0.005, 0.003])
    angles = [
        -omega0[2] * 2 * dt + 0.5 * alpha[2] * (2 * dt) ** 2,
        -omega0[2] * dt + 0.5 * alpha[2] * dt**2,
        0.0,
    ]
    estimator = initialize_extent_angular_acceleration_estimator()
    for k, angle in enumerate(angles):
        orientation = rotation_exponential(np.array([0.0, 0.0, angle]))
        extent = {
            "obstacle_id": "turn",
            "extent_tensor_world": orientation @ np.diag(axes**2) @ orientation.T,
            "extent_log_variance": 1e-14,
            "missed_steps": 0,
        }
        estimator = update_extent_angular_acceleration_estimator(
            estimator,
            (k + 1) * dt,
            [extent],
            angular_acceleration_process_std=0.1,
            relative_axis_gap=0.15,
            angular_process_std=0.01,
        )
    fast = estimator["acceleration_states"]["turn"]
    belief = {
        "obstacle_id": "turn",
        "body_index": 0,
        "center_world": body_position + np.array([0.0, 0.03, 0.0]),
        "velocity_world": np.zeros(3),
        "center_covariance": np.zeros((3, 3)),
        "velocity_covariance": np.zeros((3, 3)),
        "orientation_world": fast["orientation_world"],
        "semi_axes_mean": fast["semi_axes_mean"],
        "semi_axes_std": np.zeros(3),
        "angular_velocity_world": fast["angular_velocity_world"],
        "angular_velocity_covariance": fast["angular_velocity_covariance"],
        "angular_acceleration_world": fast["angular_acceleration_world"],
        "angular_acceleration_covariance": fast["angular_acceleration_covariance"],
    }
    scenarios = [
        r.r.r.r.r.x.r.h.scenario(0.5, "low", 0.5),
        r.r.r.r.r.x.r.h.scenario(2.0, "high", 0.5),
    ]
    actions = r.r.r.r.r.x.r.h.actions()
    feedback_args = (
        world,
        scenarios,
        actions,
        np.zeros((1, 3)),
        dt,
        30,
        10,
        r.r.r.r.r.RHO,
        r.r.r.r.r.EPSILON,
        r.r.r.r.r.METRIC,
        [0.0],
    )
    accelerated = certify_rotating_ellipsoid_robust_feedback(
        *feedback_args, [belief], 0.0, 96
    )
    constant = copy.deepcopy(belief)
    constant["angular_acceleration_world"] = np.zeros(3)
    constant["angular_acceleration_covariance"] = np.zeros((3, 3))
    constant_velocity = certify_rotating_ellipsoid_robust_feedback(
        *feedback_args, [constant], 0.0, 96
    )

    zero = initialize_extent_angular_acceleration_estimator()
    for k in range(4):
        zero = update_extent_angular_acceleration_estimator(
            zero,
            (k + 1) * r.DT,
            [r.r.belief("A", 0)],
            angular_acceleration_process_std=0.01,
            relative_axis_gap=0.15,
            angular_process_std=0.01,
        )

    retired = copy.deepcopy(base)
    for j in range(4):
        retired = update_extent_angular_acceleration_estimator(
            retired,
            (r.STEPS + j + 1) * r.DT,
            [],
            angular_acceleration_process_std=0.05,
            relative_axis_gap=0.15,
            angular_process_std=0.02,
            maximum_missed_steps=3,
        )

    estimator_hash = hashlib.sha256(
        (ROOT / "src" / "extent_angular_acceleration_estimator.py").read_bytes()
    ).hexdigest()
    sweep_hash = hashlib.sha256(
        (ROOT / "src" / "certified_rotating_ellipsoid_feedback.py").read_bytes()
    ).hexdigest()
    nongranting = all(
        not state["authority"]["execution_authorized"] for state in states.values()
    ) and not accelerated["authority"]["execution_authorized"]

    gates = [
        ("round313_two_gate_negative_evidence_is_preserved", prior["result"] == "FAIL" and prior["summary"]["gates_passed"] == 8),
        ("one_two_three_pose_statuses_remain_exact", statuses == ["insufficient_angular_history", "insufficient_acceleration_history", "estimated_angular_acceleration"]),
        ("ordinary_acceleration_endpoint_velocity_and_continuity_pass", alpha_error <= 0.01 and omega_error <= 0.015 and continuity <= 0.05),
        ("first_reacquired_velocity_retains_uncertainty_and_resets_streak", reacquisition["status"] == "insufficient_acceleration_reacquisition_history" and covariance_grew and reacquisition["observed_velocity_streak"] == 1),
        ("second_reacquired_velocity_contracts_acceleration_covariance", covariance_contracted and history[15]["acceleration_states"]["A"]["status"] == "estimated_angular_acceleration"),
        ("replay_and_frame_derivatives_are_covariant", replay and frame_alpha <= 1e-11 and frame_omega <= 1e-11),
        ("zero_acceleration_reduction_remains_exact", np.linalg.norm(zero["acceleration_states"]["A"]["angular_acceleration_world"]) <= 1e-12),
        ("corrected_fast_acceleration_is_within_bound", np.linalg.norm(fast["angular_acceleration_world"] - alpha) <= 300.0),
        ("accelerated_near_ninety_sweep_rejects_while_constant_velocity_permits", constant_velocity["selected_action"] is not None and accelerated["selected_action"] is None),
        ("retirement_sources_evidence_and_nongranting_hold", not retired["acceleration_states"] and len(retired["retired_track_ids"]) == 2 and len(estimator_hash) == 64 and len(sweep_hash) == 64 and len(hashlib.sha256(prior_bytes).hexdigest()) == 64 and nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 314,
        "title": "Corrected angular-acceleration reacquisition and sweep",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "historical_round313_result": prior["result"],
            "ordinary_acceleration_error": alpha_error,
            "ordinary_endpoint_velocity_error": omega_error,
            "first_reacquisition_status": reacquisition["status"],
            "estimated_fast_acceleration": fast["angular_acceleration_world"].tolist(),
            "fast_acceleration_error": float(np.linalg.norm(fast["angular_acceleration_world"] - alpha)),
            "constant_velocity_collision_status": constant_velocity["status"],
            "accelerated_collision_status": accelerated["status"],
            "estimator_source_sha256": estimator_hash,
            "sweep_source_sha256": sweep_hash,
            "round313_evidence_sha256": hashlib.sha256(prior_bytes).hexdigest(),
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Three-pose constant angular acceleration with two-velocity post-occlusion reacquisition drives conservative accelerated-sweep collision rejection.",
            "not_demonstrated": "Jerk, arbitrary rotational dynamics, partial views, deforming objects, hardware safety, or authority.",
        },
    }
    (ROOT / "data" / "round-314-corrected-angular-acceleration.json").write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
