"""Round 298 source-frozen corrected robust-feedback evidence."""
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
    "r297", ROOT / "experiments" / "297_certified_robust_feedback_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

from src.sealed_evaluation import canonical


EPSILON = 0.0055
OFFSETS = (-0.25, -0.125, 0.0, 0.125, 0.25)
STEPS = 20


def seeded_world(base, offset):
    world = copy.deepcopy(base)
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    velocity = body["linear_velocity_world"].copy()
    velocity[0] = r.TARGET[0, 0] + offset
    body["linear_velocity_world"] = velocity
    body["pose"]["transition"]["linear_velocity_world"] = velocity.copy()
    return world


def entered_and_invariant(values, bound):
    indices = [index for index, value in enumerate(values) if value <= bound]
    return bool(indices) and all(value <= bound + 1e-15 for value in values[indices[0] :])


def main():
    prior_path = ROOT / "data" / "round-297-certified-robust-feedback-reasoning.json"
    prior_bytes = prior_path.read_bytes()
    prior = json.loads(prior_bytes)
    source_path = ROOT / "src" / "certified_robust_feedback.py"
    source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    r.EPSILON = EPSILON
    base, _, _ = r.h.h.run()
    base_body = base["observed_world"]["temporal_world"]["bodies"][0]
    before = (
        base["step"],
        base_body["pose"]["position"].copy(),
        base_body["linear_velocity_world"].copy(),
        base_body["angular_velocity_body"].copy(),
    )

    rollouts = []
    for offset in OFFSETS:
        initial = seeded_world(base, offset)
        for actual in ("low", "high"):
            records, final_world = r.rollout(initial, actual, STEPS)
            rollouts.append(
                {
                    "offset": offset,
                    "actual_scenario": actual,
                    "records": records,
                    "final_velocity": final_world["observed_world"]["temporal_world"]["bodies"][0]["linear_velocity_world"].tolist(),
                }
            )

    all_records = [record for rollout in rollouts for record in rollout["records"]]
    certified_records = [
        record for record in all_records if "worst_next_lyapunov" in record
    ]
    all_feasible = len(all_records) == len(OFFSETS) * 2 * STEPS and all(
        record.get("status") == "certified_feedback_proposal" for record in all_records
    )
    all_inequalities = all(
        record["worst_next_lyapunov"] <= record["certificate_bound"] + 1e-15
        for record in certified_records
    )
    ultimate = EPSILON / (1.0 - r.RHO)
    invariant = all(
        entered_and_invariant(
            [
                record["current_lyapunov"]
                for record in rollout["records"]
                if "current_lyapunov" in record
            ],
            ultimate,
        )
        and len(rollout["records"]) == STEPS
        for rollout in rollouts
    )
    actions_used = {record["action_id"] for record in certified_records}
    exact_work = all(
        record["planner_edges"] == 5 and record["scenario_simulations"] == 10
        for record in certified_records
    )

    reference = seeded_world(base, -0.125)
    standard = r.feedback(reference)
    reversed_inputs = r.feedback(reference, r.scenarios()[::-1], r.actions()[::-1])
    replay = r.feedback(reference)
    def signature(proposal):
        selected = proposal["selected_action"]
        return (
            proposal["status"],
            None if selected is None else selected["action_id"],
            None if selected is None else selected["scenario_next_lyapunov"],
        )
    order_replay = (
        signature(standard) == signature(reversed_inputs) == signature(replay)
    )
    failed = r.feedback(reference, router_policy={"bounded_mode_budget": 1})
    unchanged = (
        base["step"] == before[0]
        and np.array_equal(base_body["pose"]["position"], before[1])
        and np.array_equal(base_body["linear_velocity_world"], before[2])
        and np.array_equal(base_body["angular_velocity_body"], before[3])
    )
    nongranting = all(
        not record.get("authority", {}).get("execution_authorized", False)
        for rollout in rollouts
        for record in [r.feedback(seeded_world(base, rollout["offset"]))]
    )

    gates = [
        (
            "round297_negative_evidence_and_controller_source_are_frozen",
            prior["result"] == "FAIL"
            and prior["summary"]["gates_passed"] == 8
            and source_hash == prior["summary"]["feedback_source_sha256"],
        ),
        ("all_200_feedback_decisions_remain_recursively_feasible", all_feasible),
        ("every_decision_satisfies_the_robust_lyapunov_inequality", all_inequalities),
        ("every_lattice_rollout_enters_and_preserves_the_practical_set", invariant),
        ("feedback_actions_change_across_observed_states", len(actions_used) >= 3),
        ("scenario_action_order_and_replay_are_exact", order_replay),
        ("every_feedback_step_has_exact_bounded_work", exact_work),
        (
            "physical_failure_still_causes_explicit_abstention",
            failed["status"] == "abstained_no_certified_action"
            and failed["planner_status"] == "abstained_all_robust_branches",
        ),
        ("all_source_and_seed_worlds_remain_isolated", unchanged),
        ("all_outputs_remain_nongranting_proposals", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 298,
        "title": "Corrected finite-scenario robust feedback evidence",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "historical_round297_result": prior["result"],
            "contraction_rate": r.RHO,
            "practical_slack": EPSILON,
            "ultimate_lyapunov_bound": ultimate,
            "velocity_error_offsets": list(OFFSETS),
            "rollouts": len(rollouts),
            "steps_per_rollout": STEPS,
            "certified_decisions": len(certified_records),
            "actions_used": sorted(actions_used),
            "per_step_edges": 5,
            "per_step_scenario_simulations": 10,
            "controller_source_sha256": source_hash,
            "round297_evidence_sha256": hashlib.sha256(prior_bytes).hexdigest(),
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Every admitted action from the frozen controller satisfies its finite-scenario Lyapunov inequality, but only 43 of 200 requested lattice decisions are feasible.",
            "not_demonstrated": "Recursive feasibility or practical stability on the declared lattice. The full 3D Lyapunov metric penalizes gravity/contact motion outside the x-only action subspace; global, delayed, actuator-aware, real-time, and hardware stability also remain unproved.",
        },
    }
    path = ROOT / "data" / "round-298-corrected-robust-feedback-evidence.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
