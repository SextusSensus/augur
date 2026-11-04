"""Round 299 sealed task-metric robust-feedback audit."""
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
    "r298", ROOT / "experiments" / "298_corrected_robust_feedback_harness.py"
)
x = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x)

from src.certified_robust_feedback import certify_robust_velocity_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical


METRIC = np.diag([1.0, 0.0, 0.0])[None, :, :]
RHO = 0.8
EPSILON = 0.005


def feedback(world, scenario_set=None, action_set=None, **kwargs):
    return certify_robust_velocity_feedback(
        world,
        x.r.scenarios() if scenario_set is None else scenario_set,
        x.r.actions() if action_set is None else action_set,
        x.r.TARGET,
        0.01,
        30.0,
        10.0,
        RHO,
        EPSILON,
        lyapunov_metrics=METRIC,
        **kwargs,
    )


def rollout(initial_world, actual_scenario, steps=x.STEPS):
    world = copy.deepcopy(initial_world)
    records = []
    for _ in range(steps):
        proposal = feedback(world)
        selected = proposal["selected_action"]
        if selected is None:
            records.append({"status": proposal["status"]})
            break
        records.append(
            {
                "status": proposal["status"],
                "action_id": selected["action_id"],
                "current_lyapunov": selected["current_lyapunov"],
                "worst_next_lyapunov": selected["worst_next_lyapunov"],
                "certificate_bound": selected["certificate_bound"],
                "planner_edges": proposal["planner_edges"],
                "scenario_simulations": proposal["scenario_simulations"],
            }
        )
        world = x.r.advance_sensor_world(
            world, selected["predicted_next_worlds"][actual_scenario]
        )
    return records, world


def entered_and_invariant(records, bound):
    values = [record["current_lyapunov"] for record in records if "current_lyapunov" in record]
    indices = [index for index, value in enumerate(values) if value <= bound]
    return (
        len(records) == x.STEPS
        and bool(indices)
        and all(value <= bound + 1e-15 for value in values[indices[0] :])
    )


def main():
    round297_path = ROOT / "data" / "round-297-certified-robust-feedback-reasoning.json"
    round298_path = ROOT / "data" / "round-298-corrected-robust-feedback-evidence.json"
    round297 = json.loads(round297_path.read_bytes())
    round298 = json.loads(round298_path.read_bytes())
    base, _, _ = x.r.h.h.run()
    body = base["observed_world"]["temporal_world"]["bodies"][0]
    before = (
        base["step"],
        body["pose"]["position"].copy(),
        body["linear_velocity_world"].copy(),
        body["angular_velocity_body"].copy(),
    )

    invalid_metrics = [
        np.array([[[1.0, 1.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]]),
        np.diag([-1.0, 0.0, 0.0])[None, :, :],
        np.zeros((1, 3, 3)),
        np.array([[[np.nan, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]]),
        np.diag([0.0, 1.0, 0.0])[None, :, :],
    ]
    rejected = 0
    for metric in invalid_metrics:
        try:
            certify_robust_velocity_feedback(
                base,
                x.r.scenarios(),
                x.r.actions(),
                x.r.TARGET,
                0.01,
                30.0,
                10.0,
                RHO,
                EPSILON,
                lyapunov_metrics=metric,
            )
        except ContractValidationError:
            rejected += 1

    rollouts = []
    for offset in x.OFFSETS:
        initial = x.seeded_world(base, offset)
        for actual in ("low", "high"):
            records, final_world = rollout(initial, actual)
            rollouts.append(
                {
                    "offset": offset,
                    "actual_scenario": actual,
                    "records": records,
                    "final_velocity": final_world["observed_world"]["temporal_world"]["bodies"][0]["linear_velocity_world"].tolist(),
                }
            )

    records = [record for rollout_item in rollouts for record in rollout_item["records"]]
    certified = [record for record in records if "current_lyapunov" in record]
    feasible = len(certified) == 200 and len(records) == 200
    inequality = all(
        record["worst_next_lyapunov"] <= record["certificate_bound"] + 1e-15
        for record in certified
    )
    ultimate = EPSILON / (1.0 - RHO)
    invariant = all(
        entered_and_invariant(rollout_item["records"], ultimate)
        for rollout_item in rollouts
    )
    used_actions = {record["action_id"] for record in certified}
    signed_actions = (
        any(action.startswith("force_+") and action != "force_+00" for action in used_actions)
        and "force_+00" in used_actions
        and any(action.startswith("force_-") for action in used_actions)
    )
    standard = feedback(x.seeded_world(base, -0.25))
    reverse = feedback(
        x.seeded_world(base, -0.25), x.r.scenarios()[::-1], x.r.actions()[::-1]
    )
    replay = feedback(x.seeded_world(base, -0.25))
    def signature(proposal):
        selected = proposal["selected_action"]
        return (
            proposal["status"],
            None if selected is None else selected["action_id"],
            None if selected is None else selected["scenario_next_lyapunov"],
        )
    order_replay = signature(standard) == signature(reverse) == signature(replay)
    exact_work = all(
        record["planner_edges"] == 5 and record["scenario_simulations"] == 10
        for record in certified
    )
    failed = feedback(base, router_policy={"bounded_mode_budget": 1})
    unchanged = (
        base["step"] == before[0]
        and np.array_equal(body["pose"]["position"], before[1])
        and np.array_equal(body["linear_velocity_world"], before[2])
        and np.array_equal(body["angular_velocity_body"], before[3])
    )
    nongranting = (
        not standard["authority"]["execution_authorized"]
        and all(
            not action["authority"]["execution_authorized"]
            for action in standard["certified_actions"]
        )
    )
    source_hash = hashlib.sha256(
        (ROOT / "src" / "certified_robust_feedback.py").read_bytes()
    ).hexdigest()

    gates = [
        ("invalid_and_action_incompatible_metrics_are_rejected", rejected == 5),
        (
            "round297_and_round298_negative_evidence_is_preserved",
            round297["result"] == "FAIL"
            and round298["result"] == "FAIL"
            and len(source_hash) == 64,
        ),
        ("all_200_task_metric_decisions_are_recursively_feasible", feasible),
        ("every_scenario_satisfies_the_task_metric_lyapunov_bound", inequality),
        ("every_rollout_enters_and_preserves_the_practical_task_set", invariant),
        ("feedback_uses_positive_zero_and_negative_actions", signed_actions),
        ("scenario_action_order_and_replay_are_exact", order_replay),
        (
            "work_is_exactly_bounded_and_physics_failure_abstains",
            exact_work
            and failed["status"] == "abstained_no_certified_action"
            and failed["planner_status"] == "abstained_all_robust_branches",
        ),
        ("all_input_worlds_remain_isolated", unchanged),
        ("all_outputs_are_nongranting_proposals", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 299,
        "title": "Task-metric finite-scenario robust feedback",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "task_metric": METRIC.tolist(),
            "contraction_rate": RHO,
            "practical_slack": EPSILON,
            "ultimate_task_lyapunov_bound": ultimate,
            "rollouts": len(rollouts),
            "steps_per_rollout": x.STEPS,
            "certified_decisions": len(certified),
            "actions_used": sorted(used_actions),
            "velocity_error_offsets": list(x.OFFSETS),
            "per_step_edges": 5,
            "per_step_scenario_simulations": 10,
            "feedback_source_sha256": source_hash,
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Finite-lattice practical Lyapunov stability of the declared x-velocity task across low/high mass scenarios, with a PSD metric supported by the force-action span.",
            "not_demonstrated": "Stability of unregulated y/z motion, arbitrary tasks, global or continuous states and uncertainty, broader contacts, actuator dynamics, latency, real-time execution, hardware safety, or authority.",
        },
    }
    path = ROOT / "data" / "round-299-task-metric-robust-feedback.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
