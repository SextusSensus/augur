"""Round 301 sealed environment-derived barrier audit."""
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
    "r300", ROOT / "experiments" / "300_robust_clf_cbf_feedback_harness.py"
)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

from src.certified_safe_feedback import certify_safe_robust_velocity_feedback
from src.contracts import ContractValidationError
from src.environment_barrier_derivation import derive_environment_barriers
from src.sealed_evaluation import canonical


def safe(world, derived, scenario_set=None, action_set=None, **kwargs):
    return certify_safe_robust_velocity_feedback(
        world,
        r.r.x.r.scenarios() if scenario_set is None else scenario_set,
        r.r.x.r.actions() if action_set is None else action_set,
        r.ZERO_TARGET,
        0.01,
        30.0,
        10.0,
        r.r.RHO,
        r.r.EPSILON,
        r.r.METRIC,
        derived["barrier_matrix"],
        derived["barrier_bound"],
        1.0,
        **kwargs,
    )


def main():
    prior = json.loads((ROOT / "data" / "round-300-robust-clf-cbf-feedback.json").read_bytes())
    world, _, _ = r.r.x.r.h.h.run()
    body = world["observed_world"]["temporal_world"]["bodies"][0]
    before = (
        world["step"],
        body["pose"]["position"].copy(),
        body["linear_velocity_world"].copy(),
    )
    derived = derive_environment_barriers(world)
    replay = derive_environment_barriers(world)
    positions = derived["reference_positions_world"].reshape(-1)
    reconstructed = derived["barrier_bound"] - derived["barrier_matrix"] @ positions

    malformed_worlds = []
    bad_identity = copy.deepcopy(world)
    bad_identity["observed_world"]["tracker"]["tracks"][0]["body_a"] = 99
    malformed_worlds.append((bad_identity, 3.0))
    bad_variance = copy.deepcopy(world)
    bad_variance["observed_world"]["tracker"]["tracks"][0]["gap_var"] = -1.0
    malformed_worlds.append((bad_variance, 3.0))
    bad_normal = copy.deepcopy(world)
    bad_normal["observed_world"]["tracker"]["tracks"][0]["normal_coordinates"] = np.zeros(3)
    malformed_worlds.append((bad_normal, 3.0))
    malformed_worlds.append((world, -1.0))
    rejected = 0
    for candidate, sigma in malformed_worlds:
        try:
            derive_environment_barriers(candidate, sigma)
        except ContractValidationError:
            rejected += 1

    missed_world = copy.deepcopy(world)
    missed_world["observed_world"]["tracker"]["tracks"][0]["missed_steps"] = 1
    missed = derive_environment_barriers(missed_world)

    row = derived["barrier_matrix"][0]
    normal = derived["barriers"][0]["normal_world"]
    delta_normal = np.zeros_like(positions)
    delta_normal[:3] = 0.02 * normal
    tangent = np.cross(normal, np.array([1.0, 0.0, 0.0]))
    if np.linalg.norm(tangent) <= 1e-12:
        tangent = np.cross(normal, np.array([0.0, 1.0, 0.0]))
    tangent /= np.linalg.norm(tangent)
    delta_tangent = np.zeros_like(positions)
    delta_tangent[:3] = 0.02 * tangent
    h0 = float(derived["barrier_bound"][0] - row @ positions)
    h_normal = float(derived["barrier_bound"][0] - row @ (positions + delta_normal))
    h_tangent = float(derived["barrier_bound"][0] - row @ (positions + delta_tangent))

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
    together = np.tile(np.array([0.03, -0.01, 0.02]), 2)
    relative = np.zeros(6)
    relative[:3] = np.array([0.03, 0.0, 0.0])
    dynamic_h0 = float(dynamic_derived["barrier_bound"][0] - dynamic_row @ dynamic_positions)
    dynamic_together = float(dynamic_derived["barrier_bound"][0] - dynamic_row @ (dynamic_positions + together))
    dynamic_relative = float(dynamic_derived["barrier_bound"][0] - dynamic_row @ (dynamic_positions + relative))

    q = r.r.x.r.h.h.rot(30199)
    origin = np.array([0.7, -1.1, 0.4])
    framed_world, _, _ = r.r.x.r.h.h.run(q, origin, True)
    framed = derive_environment_barriers(framed_world)
    frame_reference_error = float(np.max(np.abs(framed["reference_barrier_values"] - derived["reference_barrier_values"])))
    probe_delta = np.array([0.011, -0.007, 0.013])
    original_probe = positions.copy()
    original_probe[:3] += probe_delta
    framed_positions = framed["reference_positions_world"].reshape(-1)
    framed_probe = framed_positions.copy()
    framed_probe[:3] += q @ probe_delta
    original_value = derived["barrier_bound"] - derived["barrier_matrix"] @ original_probe
    framed_value = framed["barrier_bound"] - framed["barrier_matrix"] @ framed_probe
    frame_probe_error = float(np.max(np.abs(original_value - framed_value)))

    derived_decision = safe(world, derived)
    manual_decision = certify_safe_robust_velocity_feedback(
        world,
        r.r.x.r.scenarios(),
        r.r.x.r.actions(),
        r.ZERO_TARGET,
        0.01,
        30.0,
        10.0,
        r.r.RHO,
        r.r.EPSILON,
        r.r.METRIC,
        derived["barrier_matrix"].copy(),
        derived["barrier_bound"].copy(),
        1.0,
    )
    def decision_signature(proposal):
        selected = proposal["selected_action"]
        return (
            proposal["status"],
            None if selected is None else selected["action_id"],
        )
    equivalent = decision_signature(derived_decision) == decision_signature(manual_decision)

    closed_world = copy.deepcopy(world)
    closed_records = []
    for _ in range(20):
        proposal = safe(closed_world, derived)
        selected = proposal["selected_action"]
        if selected is None:
            break
        next_world = selected["predicted_next_worlds"]["high"]
        next_position = np.asarray(next_world["bodies"][0]["pose"]["position"])
        value = float(derived["barrier_bound"][0] - derived["barrier_matrix"][0] @ next_position)
        closed_records.append((selected["action_id"], value, proposal["planner_edges"], proposal["scenario_simulations"]))
        closed_world = r.r.x.r.advance_sensor_world(closed_world, next_world)

    unsafe_world = copy.deepcopy(world)
    unsafe_track = unsafe_world["observed_world"]["tracker"]["tracks"][0]
    unsafe_track["gap_mean"] = 0.0
    unsafe_track["gap_var"] = 1e-4
    unsafe_derived = derive_environment_barriers(unsafe_world)
    unsafe_decision = safe(unsafe_world, unsafe_derived)
    unchanged = (
        world["step"] == before[0]
        and np.array_equal(body["pose"]["position"], before[1])
        and np.array_equal(body["linear_velocity_world"], before[2])
    )
    source_hash = hashlib.sha256((ROOT / "src" / "environment_barrier_derivation.py").read_bytes()).hexdigest()
    nongranting = (
        not derived["authority"]["execution_authorized"]
        and not derived_decision["authority"]["execution_authorized"]
    )

    gates = [
        ("malformed_environment_barrier_inputs_are_rejected", rejected == 4),
        ("live_tracks_are_ordered_and_missed_tracks_are_explicit", len(derived["barriers"]) == 1 and not missed["barriers"] and len(missed["ignored_tracks"]) == 1),
        ("reference_values_equal_lower_confidence_gaps", np.array_equal(reconstructed, derived["reference_barrier_values"])),
        ("static_and_dynamic_translation_semantics_are_exact", abs(h_normal - (h0 + 0.02)) <= 1e-15 and abs(h_tangent - h0) <= 1e-15 and abs(dynamic_together - dynamic_h0) <= 1e-15 and abs(dynamic_relative - (dynamic_h0 + 0.03)) <= 1e-15),
        ("rigid_world_frame_covariance_preserves_barrier_values", frame_reference_error <= 1e-14 and frame_probe_error <= 1e-14),
        ("derived_and_equivalent_manual_barriers_choose_identically", equivalent),
        ("derived_barrier_drives_safe_closed_loop_feedback", len(closed_records) == 20 and min(record[1] for record in closed_records) >= -1e-15),
        ("negative_lower_confidence_gap_causes_explicit_abstention", not unsafe_derived["conservative_set_initially_feasible"] and unsafe_decision["status"] == "abstained_initial_state_outside_safe_set"),
        ("replay_is_exact_inputs_are_isolated_and_work_is_bounded", np.array_equal(derived["barrier_matrix"], replay["barrier_matrix"]) and np.array_equal(derived["barrier_bound"], replay["barrier_bound"]) and unchanged and all(record[2:] == (5, 10) for record in closed_records) and prior["result"] == "PASS" and len(source_hash) == 64),
        ("derivation_and_feedback_remain_nongranting", nongranting),
    ]
    result = "PASS" if all(value for _, value in gates) else "FAIL"
    output = {
        "round": 301,
        "title": "Environment-derived conservative safety barriers",
        "result": result,
        "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
        "summary": {
            "gates_passed": sum(bool(value) for _, value in gates),
            "gates_total": len(gates),
            "derived_barriers": len(derived["barriers"]),
            "track_ids": [item["track_id"] for item in derived["barriers"]],
            "reference_lower_gap": derived["reference_barrier_values"].tolist(),
            "closed_loop_steps": len(closed_records),
            "minimum_closed_loop_barrier": min((record[1] for record in closed_records), default=None),
            "frame_reference_error": frame_reference_error,
            "frame_probe_error": frame_probe_error,
            "environment_barrier_source_sha256": source_hash,
            "proposal_only": True,
            "runtime_active": False,
            "hardware_approved": False,
            "execution_authorized": False,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Live nonvisual tracked relations deterministically produce provenance-linked conservative local linearizations with frame covariance and explicit abstention.",
            "not_demonstrated": "Safe closed-loop composition: the tracked support gap is a compliant contact coordinate, so a rigid center-position half-space admits no action. Shape inference, global geometry, delay robustness, hardware safety, and authority also remain unproved.",
        },
    }
    path = ROOT / "data" / "round-301-environment-derived-barriers.json"
    path.write_bytes(canonical(output))
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
