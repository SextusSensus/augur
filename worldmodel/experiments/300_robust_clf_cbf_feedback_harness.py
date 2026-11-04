"""Round 300 sealed robust CLF-CBF feedback audit."""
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
    "r299", ROOT / "experiments" / "299_task_metric_feedback_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

from src.certified_safe_feedback import certify_safe_robust_velocity_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical


MATRIX = np.array([[1.0, 0.0, 0.0]])
ZERO_TARGET = np.zeros((1, 3))


def safe_feedback(world, target, upper, scenario_set=None, action_set=None, alpha=1.0, **kwargs):
    return certify_safe_robust_velocity_feedback(
        world,
        r.x.r.scenarios() if scenario_set is None else scenario_set,
        r.x.r.actions() if action_set is None else action_set,
        target,
        0.01,
        30.0,
        10.0,
        r.RHO,
        r.EPSILON,
        r.METRIC,
        MATRIX,
        np.array([upper]),
        alpha,
        **kwargs,
    )


def seed(base, velocity_x):
    world = copy.deepcopy(base)
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    velocity = body["linear_velocity_world"].copy()
    velocity[0] = velocity_x
    body["linear_velocity_world"] = velocity
    body["pose"]["transition"]["linear_velocity_world"] = velocity.copy()
    return world


def rollout(initial, actual, upper, steps=20):
    world = copy.deepcopy(initial)
    records = []
    for _ in range(steps):
        proposal = safe_feedback(world, ZERO_TARGET, upper, alpha=0.5)
        selected = proposal["selected_action"]
        if selected is None:
            records.append({"status": proposal["status"]})
            break
        next_world = selected["predicted_next_worlds"][actual]
        next_position = np.asarray(next_world["bodies"][0]["pose"]["position"])
        records.append(
            {
                "status": proposal["status"],
                "action_id": selected["action_id"],
                "worst_next_lyapunov": selected["worst_next_lyapunov"],
                "certificate_bound": selected["certificate_bound"],
                "minimum_scenario_barrier": min(
                    float(np.min(values))
                    for values in selected["scenario_next_barrier_values"].values()
                ),
                "minimum_barrier_threshold": float(np.min(selected["barrier_threshold"])),
                "actual_next_barrier": float(upper - next_position[0]),
                "planner_edges": proposal["planner_edges"],
                "scenario_simulations": proposal["scenario_simulations"],
            }
        )
        world = r.x.r.advance_sensor_world(world, next_world)
    return records


def main():
    prior_path = ROOT / "data" / "round-299-task-metric-robust-feedback.json"
    prior = json.loads(prior_path.read_bytes())
    base, _, _ = r.x.r.h.h.run()
    body = base["observed_world"]["temporal_world"]["bodies"][0]
    initial_x = float(body["pose"]["position"][0])
    before = (
        base["step"],
        body["pose"]["position"].copy(),
        body["linear_velocity_world"].copy(),
        body["angular_velocity_body"].copy(),
    )

    malformed = [
        (np.zeros((0, 3)), np.zeros(0), 1.0),
        (np.zeros((1, 2)), np.zeros(1), 1.0),
        (np.zeros((1, 3)), np.zeros(1), 1.0),
        (MATRIX, np.zeros(2), 1.0),
        (MATRIX, np.zeros(1), 0.0),
    ]
    rejected = 0
    for matrix, bound, alpha in malformed:
        try:
            certify_safe_robust_velocity_feedback(
                base,
                r.x.r.scenarios(),
                r.x.r.actions(),
                ZERO_TARGET,
                0.01,
                30.0,
                10.0,
                r.RHO,
                r.EPSILON,
                r.METRIC,
                matrix,
                bound,
                alpha,
            )
        except ContractValidationError:
            rejected += 1

    intervention_upper = initial_x + 0.003
    unconstrained = r.feedback(base)
    intervention = safe_feedback(base, r.x.r.TARGET, intervention_upper)
    intervention_changed = (
        unconstrained["selected_action"] is not None
        and intervention["selected_action"] is not None
        and unconstrained["selected_action"]["action_id"]
        != intervention["selected_action"]["action_id"]
    )

    unsafe = safe_feedback(base, ZERO_TARGET, initial_x - 0.001)
    failed = safe_feedback(
        base, ZERO_TARGET, initial_x + 0.03, router_policy={"bounded_mode_budget": 1}
    )

    upper = initial_x + 0.03
    rollouts = []
    for velocity in (-0.2, 0.0, 0.2):
        initial = seed(base, velocity)
        for actual in ("low", "high"):
            records = rollout(initial, actual, upper)
            rollouts.append({"velocity": velocity, "actual": actual, "records": records})
    records = [record for item in rollouts for record in item["records"]]
    certified = [record for record in records if "action_id" in record]
    feasible = len(records) == 120 and len(certified) == 120
    clf_valid = all(
        record["worst_next_lyapunov"] <= record["certificate_bound"] + 1e-15
        for record in certified
    )
    cbf_valid = all(
        record["minimum_scenario_barrier"]
        >= record["minimum_barrier_threshold"] - 1e-15
        for record in certified
    )
    realized_safe = all(record["actual_next_barrier"] >= -1e-15 for record in certified)
    exact_work = all(
        record["planner_edges"] == 5 and record["scenario_simulations"] == 10
        for record in certified
    )

    standard = safe_feedback(seed(base, 0.2), ZERO_TARGET, upper)
    reverse = safe_feedback(
        seed(base, 0.2),
        ZERO_TARGET,
        upper,
        r.x.r.scenarios()[::-1],
        r.x.r.actions()[::-1],
    )
    replay = safe_feedback(seed(base, 0.2), ZERO_TARGET, upper)
    def signature(proposal):
        selected = proposal["selected_action"]
        return (
            proposal["status"],
            None if selected is None else selected["action_id"],
            None if selected is None else selected["scenario_next_lyapunov"],
        )
    order_replay = signature(standard) == signature(reverse) == signature(replay)
    unchanged = (
        base["step"] == before[0]
        and np.array_equal(body["pose"]["position"], before[1])
        and np.array_equal(body["linear_velocity_world"], before[2])
        and np.array_equal(body["angular_velocity_body"], before[3])
    )
    nongranting = (
        not intervention["authority"]["execution_authorized"]
        and intervention["selected_action"] is not None
        and not intervention["selected_action"]["authority"]["execution_authorized"]
    )
    source_hash = hashlib.sha256(
        (ROOT / "src" / "certified_safe_feedback.py").read_bytes()
    ).hexdigest()

    gates = [
        ("malformed_barrier_contracts_are_rejected", rejected == len(malformed)),
        (
            "barrier_filters_an_unsafe_clf_preference",
            intervention_changed
            and intervention["selected_action"]["action_id"]
            != intervention["base_selected_action_id"],
        ),
        ("all_selected_actions_satisfy_clf_and_cbf_inequalities", clf_valid and cbf_valid),
        ("all_six_closed_loop_rollouts_remain_safe_and_feasible", feasible and realized_safe),
        (
            "unsafe_input_and_physics_failure_abstain_explicitly",
            unsafe["status"] == "abstained_initial_state_outside_safe_set"
            and failed["status"] == "abstained_no_joint_clf_cbf_action"
            and failed["planner_status"] == "abstained_all_robust_branches",
        ),
        ("scenario_action_order_and_replay_are_exact", order_replay),
        ("every_decision_has_exact_bounded_work", exact_work),
        ("round299_accepted_basis_and_new_source_are_recorded", prior["result"] == "PASS" and len(source_hash) == 64),
        ("all_source_worlds_remain_isolated", unchanged),
        ("all_outputs_remain_nongranting_proposals", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 300,
        "title": "Robust control-Lyapunov/control-barrier feedback",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "barrier_matrix": MATRIX.tolist(),
            "intervention_upper_bound": intervention_upper,
            "unconstrained_action": None if unconstrained["selected_action"] is None else unconstrained["selected_action"]["action_id"],
            "safe_action": None if intervention["selected_action"] is None else intervention["selected_action"]["action_id"],
            "rollouts": len(rollouts),
            "steps_per_rollout": 20,
            "certified_decisions": len(certified),
            "minimum_realized_barrier": min((record["actual_next_barrier"] for record in certified), default=None),
            "per_step_edges": 5,
            "per_step_scenario_simulations": 10,
            "safe_feedback_source_sha256": source_hash,
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Joint finite-scenario CLF-CBF action filtering preserves the declared linear position-safe set while regulating the declared x-velocity task over finite virtual rollouts.",
            "not_demonstrated": "Arbitrary-geometry collision safety, global recursive feasibility, delay and actuator robustness, continuous uncertainty, real-time execution, hardware safety, or authority.",
        },
    }
    path = ROOT / "data" / "round-300-robust-clf-cbf-feedback.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
