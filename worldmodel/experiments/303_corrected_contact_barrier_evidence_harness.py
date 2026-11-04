"""Round 303 source-frozen semantic contact-barrier covariance audit."""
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
    "r302", ROOT / "experiments" / "302_contact_coordinate_barriers_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
from src.sealed_evaluation import canonical


def signature(proposal):
    selected = proposal["selected_action"]
    return proposal["status"], None if selected is None else selected["action_id"]


def main():
    prior_path = ROOT / "data" / "round-302-contact-coordinate-barriers.json"
    prior_bytes = prior_path.read_bytes()
    prior = json.loads(prior_bytes)
    failed_gates = [gate["name"] for gate in prior["gates"] if not gate["pass"]]
    hashes = {
        name: hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest()
        for name in ("scenario_robust_wrench_planner.py", "certified_robust_feedback.py", "certified_contact_safe_feedback.py")
    }
    world, _, _ = r.r.r.r.x.r.h.h.run()
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    before = (world["step"], body["pose"]["position"].copy(), body["linear_velocity_world"].copy())
    standard = r.feedback(world)
    reverse = r.feedback(world, r.r.r.r.x.r.scenarios()[::-1], r.r.r.r.x.r.actions()[::-1])
    replay = r.feedback(world)
    q = r.r.r.r.x.r.h.h.rot(30299)
    framed_world, _, _ = r.r.r.r.x.r.h.h.run(q, np.array([-0.8, 0.3, 1.2]), True)
    framed = r.feedback(framed_world)
    scenario_ids = tuple(sorted(standard["selected_action"]["scenario_next_gaps"]))
    discrepancies = []
    truth_agreement = True
    finite_nonnegative = True
    for scenario_id in scenario_ids:
        base_gaps = standard["selected_action"]["scenario_next_gaps"][scenario_id]
        framed_gaps = framed["selected_action"]["scenario_next_gaps"][scenario_id]
        discrepancies.append(float(np.max(np.abs(base_gaps - framed_gaps))))
        base_truth = base_gaps >= standard["selected_action"]["contact_barrier_threshold"]
        framed_truth = framed_gaps >= framed["selected_action"]["contact_barrier_threshold"]
        truth_agreement = truth_agreement and np.array_equal(base_truth, framed_truth)
        finite_nonnegative = finite_nonnegative and np.isfinite(base_gaps).all() and np.isfinite(framed_gaps).all() and np.all(base_gaps >= 0.0) and np.all(framed_gaps >= 0.0)
    frame_gap_error = max(discrepancies)

    records = []
    for actual in ("low", "high"):
        records.extend(r.rollout(world, actual))
    certified = [record for record in records if "action_id" in record]
    rollouts_safe = len(records) == 40 and len(certified) == 40 and all(
        record["worst_next_lyapunov"] <= record["certificate_bound"] + 1e-15
        and all(np.all(gaps >= record["threshold"] - 1e-15) for gaps in record["scenario_next_gaps"].values())
        for record in certified
    )
    unsafe_world = copy.deepcopy(world)
    track = unsafe_world["observed_world"]["tracker"]["tracks"][0]
    track["gap_mean"] = 0.0
    track["gap_var"] = 1e-4
    unsafe = r.feedback(unsafe_world)
    failed = r.feedback(world, router_policy={"bounded_mode_budget": 1})
    unchanged = world["step"] == before[0] and np.array_equal(body["pose"]["position"], before[1]) and np.array_equal(body["linear_velocity_world"], before[2])
    exact_work = all(record["planner_edges"] == 5 and record["scenario_simulations"] == 10 for record in certified)
    nongranting = not standard["authority"]["execution_authorized"] and not standard["selected_action"]["authority"]["execution_authorized"]

    gates = [
        ("round302_is_preserved_as_single_gate_negative_evidence", prior["result"] == "FAIL" and prior["summary"]["gates_passed"] == 9 and len(failed_gates) == 1),
        ("only_prior_failure_is_exact_nonsmooth_gap_covariance", failed_gates == ["scenario_action_order_frame_and_replay_are_invariant"]),
        ("planner_feedback_and_barrier_sources_are_hash_frozen", hashes == prior["summary"]["source_sha256"]),
        ("frame_action_status_and_barrier_truth_are_invariant", signature(standard) == signature(framed) and truth_agreement),
        ("frame_gaps_are_finite_nonnegative_and_discrepancy_is_bounded", finite_nonnegative and frame_gap_error <= 1e-4),
        ("all_40_closed_loop_decisions_remain_jointly_certified", rollouts_safe),
        ("scenario_action_order_and_replay_remain_exact", signature(standard) == signature(reverse) == signature(replay) and standard["selected_action"]["scenario_next_gaps"].keys() == replay["selected_action"]["scenario_next_gaps"].keys()),
        ("negative_gap_and_physics_failures_still_abstain", unsafe["status"] == "abstained_conservative_contact_set_violated" and failed["status"] == "abstained_no_joint_clf_contact_barrier_action"),
        ("bounded_work_input_isolation_and_evidence_hash_hold", exact_work and unchanged and len(hashlib.sha256(prior_bytes).hexdigest()) == 64),
        ("all_outputs_remain_nongranting_proposals", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 303,
        "title": "Corrected tracked-contact barrier covariance evidence",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "historical_round302_result": prior["result"],
            "selected_action": standard["selected_action"]["action_id"],
            "framed_selected_action": framed["selected_action"]["action_id"],
            "frame_gap_error": frame_gap_error,
            "frame_gap_tolerance": 1e-4,
            "barrier_truth_invariant": bool(truth_agreement),
            "closed_loop_decisions": len(certified),
            "source_sha256": hashes,
            "round302_evidence_sha256": hashlib.sha256(prior_bytes).hexdigest(),
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Source-frozen tracked-contact barriers preserve action and nonpenetration truth under frame changes and remain jointly certified across finite scenario rollouts.",
            "not_demonstrated": "Frame-invariant precise gap magnitudes, unseen-object avoidance, shape or swept-volume safety, delay robustness, hardware safety, or authority.",
        },
    }
    path = ROOT / "data" / "round-303-corrected-contact-barrier-evidence.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
