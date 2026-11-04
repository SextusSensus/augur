"""Round 297 sealed finite-scenario Lyapunov feedback audit."""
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
    "r295", ROOT / "experiments" / "295_scenario_robust_wrench_planning_harness.py"
)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

from src.certified_robust_feedback import certify_robust_velocity_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical


RHO = 0.8
EPSILON = 0.005
TARGET = np.array([[0.3, 0.0, 0.0]])


def actions():
    return [
        {
            "action_id": f"force_{force:+03.0f}",
            "force_world": [[force, 0.0, 0.0]],
            "torque_body": [[0.0, 0.0, 0.0]],
        }
        for force in (-20.0, -10.0, 0.0, 10.0, 20.0)
    ]


def scenarios():
    return [h.scenario(0.5, "low", 0.5), h.scenario(2.0, "high", 0.5)]


def feedback(world, scenario_set=None, action_set=None, **kwargs):
    return certify_robust_velocity_feedback(
        world,
        scenarios() if scenario_set is None else scenario_set,
        actions() if action_set is None else action_set,
        TARGET,
        0.01,
        30.0,
        10.0,
        RHO,
        EPSILON,
        **kwargs,
    )


def advance_sensor_world(sensor_world, next_temporal_world):
    result = copy.deepcopy(sensor_world)
    result["step"] = next_temporal_world["step"]
    result["observed_world"]["step"] = next_temporal_world["step"]
    result["observed_world"]["temporal_world"] = next_temporal_world
    return result


def rollout(initial_world, actual_scenario_id, steps=12):
    world = copy.deepcopy(initial_world)
    records = []
    for _ in range(steps):
        proposal = feedback(world)
        if proposal["selected_action"] is None:
            records.append({"status": proposal["status"]})
            break
        selected = proposal["selected_action"]
        records.append(
            {
                "status": proposal["status"],
                "action_id": selected["action_id"],
                "current_lyapunov": selected["current_lyapunov"],
                "worst_next_lyapunov": selected["worst_next_lyapunov"],
                "certificate_bound": selected["certificate_bound"],
                "margin": selected["margin"],
                "planner_edges": proposal["planner_edges"],
                "scenario_simulations": proposal["scenario_simulations"],
            }
        )
        world = advance_sensor_world(
            world, selected["predicted_next_worlds"][actual_scenario_id]
        )
    return records, world


def main():
    world, _, _ = h.h.run()
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    before = {
        "step": world["step"],
        "position": body["pose"]["position"].copy(),
        "linear": body["linear_velocity_world"].copy(),
        "angular": body["angular_velocity_body"].copy(),
    }
    initial = feedback(world)
    reverse = feedback(world, scenarios()[::-1], actions()[::-1])
    replay = feedback(world)
    low_records, low_world = rollout(world, "low")
    high_records, high_world = rollout(world, "high")
    forced_failure = feedback(world, router_policy={"bounded_mode_budget": 1})

    malformed_rejected = 0
    for rho, epsilon in ((1.0, EPSILON), (RHO, -1.0)):
        try:
            certify_robust_velocity_feedback(
                world, scenarios(), actions(), TARGET, 0.01, 30.0, 10.0, rho, epsilon
            )
        except ContractValidationError:
            malformed_rejected += 1

    ultimate = EPSILON / (1.0 - RHO)
    rollout_records = low_records + high_records
    certified_records = [
        record for record in rollout_records if "current_lyapunov" in record
    ]
    all_certified = all(
        record.get("worst_next_lyapunov", np.inf)
        <= record.get("certificate_bound", -np.inf) + 1e-15
        for record in certified_records
    )
    low_values = [
        record["current_lyapunov"]
        for record in low_records
        if "current_lyapunov" in record
    ]
    high_values = [
        record["current_lyapunov"]
        for record in high_records
        if "current_lyapunov" in record
    ]
    low_entered = any(value <= ultimate for value in low_values)
    high_entered = any(value <= ultimate for value in high_values)
    low_actions = [record["action_id"] for record in low_records if "action_id" in record]
    high_actions = [record["action_id"] for record in high_records if "action_id" in record]
    changed_actions = len(set(low_actions + high_actions)) >= 2
    expected_edges = len(actions())
    exact_work = all(
        record["planner_edges"] == expected_edges
        and record["scenario_simulations"] == 2 * expected_edges
        for record in certified_records
    )
    initial_selected = initial["selected_action"]
    reverse_selected = reverse["selected_action"]
    replay_selected = replay["selected_action"]
    order_replay = (
        initial_selected["action_id"] == reverse_selected["action_id"]
        == replay_selected["action_id"]
        and initial_selected["scenario_next_lyapunov"]
        == reverse_selected["scenario_next_lyapunov"]
        == replay_selected["scenario_next_lyapunov"]
    )
    unchanged = (
        world["step"] == before["step"]
        and np.array_equal(body["pose"]["position"], before["position"])
        and np.array_equal(body["linear_velocity_world"], before["linear"])
        and np.array_equal(body["angular_velocity_body"], before["angular"])
    )
    nongranting = (
        not initial["authority"]["execution_authorized"]
        and not initial_selected["authority"]["execution_authorized"]
        and all(
            not item["authority"]["execution_authorized"]
            for item in initial["certified_actions"]
        )
    )
    source_hash = hashlib.sha256(
        (ROOT / "src" / "certified_robust_feedback.py").read_bytes()
    ).hexdigest()

    gates = [
        ("malformed_stability_contracts_are_rejected", malformed_rejected == 2),
        (
            "selected_action_is_certified_for_every_declared_scenario",
            initial_selected is not None
            and set(initial_selected["scenario_next_lyapunov"]) == {"low", "high"},
        ),
        (
            "both_mass_plants_enter_the_practical_invariant_set",
            low_entered and high_entered,
        ),
        (
            "every_accepted_step_satisfies_the_lyapunov_inequality",
            all_certified and len(certified_records) == 24,
        ),
        ("observed_state_changes_the_feedback_action", changed_actions),
        ("scenario_action_order_and_replay_are_exact", order_replay),
        ("one_step_planning_work_is_exactly_bounded", exact_work),
        (
            "physics_failure_causes_explicit_abstention",
            forced_failure["status"] == "abstained_no_certified_action"
            and forced_failure["planner_status"]
            == "abstained_all_robust_branches",
        ),
        ("live_input_world_is_unchanged", unchanged),
        ("all_feedback_outputs_are_nongranting_proposals", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 297,
        "title": "Certified finite-scenario robust feedback reasoning",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "contraction_rate": RHO,
            "practical_slack": EPSILON,
            "ultimate_lyapunov_bound": ultimate,
            "initial_lyapunov": initial["current_lyapunov"],
            "initial_action": initial_selected["action_id"] if initial_selected else None,
            "low_mass_actions": low_actions,
            "high_mass_actions": high_actions,
            "low_mass_lyapunov": low_values,
            "high_mass_lyapunov": high_values,
            "low_mass_final_velocity": low_world["observed_world"]["temporal_world"]["bodies"][0]["linear_velocity_world"].tolist(),
            "high_mass_final_velocity": high_world["observed_world"]["temporal_world"]["bodies"][0]["linear_velocity_world"].tolist(),
            "per_step_edges": expected_edges,
            "per_step_scenario_simulations": 2 * expected_edges,
            "feedback_source_sha256": source_hash,
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Every admitted common wrench action satisfies the one-step Lyapunov inequality across every declared mass scenario, with bounded deterministic work.",
            "not_demonstrated": "Recursive feasibility or practical stability; the low-mass rollout abstains after one step. Also unproved are global or asymptotic stability, continuous-distribution robustness, actuator and latency effects, real-time deadlines, hardware execution, and authority.",
        },
    }
    path = ROOT / "data" / "round-297-certified-robust-feedback-reasoning.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
