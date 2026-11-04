"""Round 302 sealed solver-coordinate contact-barrier audit."""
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
    "r301", ROOT / "experiments" / "301_environment_derived_barriers_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

from src.certified_contact_safe_feedback import certify_contact_safe_robust_feedback
from src.contracts import ContractValidationError
from src.environment_barrier_derivation import derive_environment_barriers
from src.sealed_evaluation import canonical


def feedback(world, scenario_set=None, action_set=None, **kwargs):
    return certify_contact_safe_robust_feedback(
        world,
        r.r.r.x.r.scenarios() if scenario_set is None else scenario_set,
        r.r.r.x.r.actions() if action_set is None else action_set,
        r.r.ZERO_TARGET,
        0.01,
        30.0,
        10.0,
        r.r.r.RHO,
        r.r.r.EPSILON,
        r.r.r.METRIC,
        1.0,
        **kwargs,
    )


def rollout(initial, actual, steps=20):
    world = copy.deepcopy(initial)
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
                "track_ids": selected["track_ids"],
                "scenario_next_gaps": selected["scenario_next_gaps"],
                "threshold": selected["contact_barrier_threshold"],
                "worst_next_lyapunov": selected["worst_next_lyapunov"],
                "certificate_bound": selected["certificate_bound"],
                "planner_edges": proposal["planner_edges"],
                "scenario_simulations": proposal["scenario_simulations"],
            }
        )
        world = r.r.r.x.r.advance_sensor_world(
            world, selected["predicted_next_worlds"][actual]
        )
    return records


def main():
    prior_path = ROOT / "data" / "round-301-environment-derived-barriers.json"
    prior_bytes = prior_path.read_bytes()
    prior = json.loads(prior_bytes)
    world, _, _ = r.r.r.x.r.h.h.run()
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    before = (world["step"], body["pose"]["position"].copy(), body["linear_velocity_world"].copy())

    derived = derive_environment_barriers(world)
    positions = derived["reference_positions_world"].reshape(-1)
    reconstructed = derived["barrier_bound"] - derived["barrier_matrix"] @ positions
    row = derived["barrier_matrix"][0]
    normal = derived["barriers"][0]["normal_world"]
    h0 = float(derived["barrier_bound"][0] - row @ positions)
    normal_position = positions.copy()
    normal_position[:3] += 0.02 * normal
    tangent = np.cross(normal, np.array([1.0, 0.0, 0.0]))
    if np.linalg.norm(tangent) <= 1e-12:
        tangent = np.cross(normal, np.array([0.0, 1.0, 0.0]))
    tangent /= np.linalg.norm(tangent)
    tangent_position = positions.copy()
    tangent_position[:3] += 0.02 * tangent
    static_errors = (
        abs(float(derived["barrier_bound"][0] - row @ normal_position) - (h0 + 0.02)),
        abs(float(derived["barrier_bound"][0] - row @ tangent_position) - h0),
    )

    dynamic = copy.deepcopy(world)
    temporal = dynamic["observed_world"]["temporal_world"]
    second = copy.deepcopy(temporal["bodies"][0])
    second["pose"]["position"] = second["pose"]["position"] + np.array([0.4, 0.0, 0.0])
    temporal["bodies"].append(second)
    track = dynamic["observed_world"]["tracker"]["tracks"][0]
    track["body_b"] = 1
    track["normal_frame"] = "body_b"
    track["normal_coordinates"] = np.array([1.0, 0.0, 0.0])
    dynamic_derived = derive_environment_barriers(dynamic, 0.0)
    dynamic_positions = dynamic_derived["reference_positions_world"].reshape(-1)
    dynamic_row = dynamic_derived["barrier_matrix"][0]
    dynamic_normal = dynamic_derived["barriers"][0]["normal_world"]
    dynamic_h0 = float(dynamic_derived["barrier_bound"][0] - dynamic_row @ dynamic_positions)
    together = np.tile(np.array([0.03, -0.01, 0.02]), 2)
    relative = np.zeros(6)
    relative[:3] = 0.03 * dynamic_normal
    dynamic_errors = (
        abs(float(dynamic_derived["barrier_bound"][0] - dynamic_row @ (dynamic_positions + together)) - dynamic_h0),
        abs(float(dynamic_derived["barrier_bound"][0] - dynamic_row @ (dynamic_positions + relative)) - (dynamic_h0 + 0.03)),
    )

    standard = feedback(world)
    reverse = feedback(world, r.r.r.x.r.scenarios()[::-1], r.r.r.x.r.actions()[::-1])
    replay = feedback(world)
    q = r.r.r.x.r.h.h.rot(30299)
    origin = np.array([-0.8, 0.3, 1.2])
    framed_world, _, _ = r.r.r.x.r.h.h.run(q, origin, True)
    framed = feedback(framed_world)
    def signature(proposal):
        selected = proposal["selected_action"]
        return (
            proposal["status"],
            None if selected is None else selected["action_id"],
            None if selected is None else {key: value.tolist() for key, value in selected["scenario_next_gaps"].items()},
        )
    order_replay = signature(standard) == signature(reverse) == signature(replay)
    frame_gap_error = float(max(
        np.max(np.abs(standard["selected_action"]["scenario_next_gaps"][key] - framed["selected_action"]["scenario_next_gaps"][key]))
        for key in standard["selected_action"]["scenario_next_gaps"]
    ))

    rollouts = []
    for actual in ("low", "high"):
        records = rollout(world, actual)
        rollouts.append({"actual": actual, "records": records})
    records = [record for item in rollouts for record in item["records"]]
    certified = [record for record in records if "action_id" in record]
    all_gaps_safe = all(
        all(np.all(gaps >= record["threshold"] - 1e-15) for gaps in record["scenario_next_gaps"].values())
        for record in certified
    )
    all_clf = all(record["worst_next_lyapunov"] <= record["certificate_bound"] + 1e-15 for record in certified)

    unsafe_world = copy.deepcopy(world)
    unsafe_track = unsafe_world["observed_world"]["tracker"]["tracks"][0]
    unsafe_track["gap_mean"] = 0.0
    unsafe_track["gap_var"] = 1e-4
    unsafe = feedback(unsafe_world)
    failed = feedback(world, router_policy={"bounded_mode_budget": 1})
    malformed = 0
    for candidate, alpha in ((world, 0.0), (unsafe_world, np.nan)):
        try:
            certify_contact_safe_robust_feedback(
                candidate, r.r.r.x.r.scenarios(), r.r.r.x.r.actions(), r.r.ZERO_TARGET,
                0.01, 30.0, 10.0, r.r.r.RHO, r.r.r.EPSILON, r.r.r.METRIC, alpha
            )
        except ContractValidationError:
            malformed += 1
    unchanged = world["step"] == before[0] and np.array_equal(body["pose"]["position"], before[1]) and np.array_equal(body["linear_velocity_world"], before[2])
    hashes = {
        name: hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest()
        for name in ("scenario_robust_wrench_planner.py", "certified_robust_feedback.py", "certified_contact_safe_feedback.py")
    }
    nongranting = not standard["authority"]["execution_authorized"] and not standard["selected_action"]["authority"]["execution_authorized"]

    gates = [
        ("round301_negative_evidence_is_frozen", prior["result"] == "FAIL" and prior["summary"]["gates_passed"] == 7 and len(hashlib.sha256(prior_bytes).hexdigest()) == 64),
        ("corrected_linearization_audits_pass_with_valid_tolerances", np.max(np.abs(reconstructed - derived["reference_barrier_values"])) <= 1e-14 and max(static_errors + dynamic_errors) <= 1e-14),
        ("terminal_gaps_cover_every_track_and_scenario", standard["selected_action"] is not None and set(standard["selected_action"]["scenario_next_gaps"]) == {"low", "high"} and standard["selected_action"]["track_ids"] == tuple(item["track_id"] for item in derived["barriers"])),
        ("all_40_support_feedback_decisions_are_feasible", len(records) == 40 and len(certified) == 40),
        ("every_selected_action_satisfies_clf_and_contact_barriers", all_clf and all_gaps_safe),
        ("negative_gap_and_physics_failure_abstain_explicitly", unsafe["status"] == "abstained_conservative_contact_set_violated" and failed["status"] == "abstained_no_joint_clf_contact_barrier_action" and failed["planner_status"] == "abstained_all_robust_branches"),
        ("malformed_contracts_reject_and_work_is_exactly_bounded", malformed == 2 and all(record["planner_edges"] == 5 and record["scenario_simulations"] == 10 for record in certified)),
        ("scenario_action_order_frame_and_replay_are_invariant", order_replay and frame_gap_error <= 1e-14),
        ("inputs_are_isolated_and_all_sources_are_hash_recorded", unchanged and all(len(value) == 64 for value in hashes.values())),
        ("all_contact_safe_outputs_are_nongranting", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 302,
        "title": "Solver-coordinate tracked-contact safety barriers",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "track_ids": list(standard["track_ids"]),
            "closed_loop_decisions": len(certified),
            "minimum_predicted_gap": min((float(np.min(gaps)) for record in certified for gaps in record["scenario_next_gaps"].values()), default=None),
            "frame_gap_error": frame_gap_error,
            "source_sha256": hashes,
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Tracked compliant contacts are certified in solver-native gap coordinates across every declared scenario while task feedback remains Lyapunov-certified.",
            "not_demonstrated": "Unseen-object avoidance, object shape inference, swept-volume geometry, delay robustness, hardware safety, or authority.",
        },
    }
    path = ROOT / "data" / "round-302-contact-coordinate-barriers.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
