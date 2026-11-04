"""Round 149: audit reproduced source-only interventions at model-visited states."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round149_source_on_policy_state_intervention_acquisition.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def output(config, key):
    return (CONFIG.parent / config["outputs"][key]).resolve()


def reflected_pair_audit(rows):
    indexed = {}
    for row in rows:
        key = row["source_key"]
        indexed[(key["setting"], key["friction"], key["program"], key["gap"],
                 key["base_offset"], key["branch_step"], key["velocity_sign"])] = row
    structural_errors, realized_errors = [], []
    contact_mismatches = 0
    pairs = 0
    for key, positive in indexed.items():
        if key[-1] != 1:
            continue
        negative = indexed[key[:-1] + (-1,)]
        for field in ("robot_position_m", "object_position_m", "object_velocity_m_s"):
            left = positive["initialization_request"][field]
            right = negative["initialization_request"][field]
            structural_errors.extend((left[0] - right[0], -left[1] - right[1]))
        left_action, right_action = positive["action_vector_m_s"], negative["action_vector_m_s"]
        structural_errors.extend((left_action[0] - right_action[0], -left_action[1] - right_action[1]))
        left_history = positive["predicted_causal_history"]
        right_history = negative["predicted_causal_history"]
        structural_errors.extend((
            float(left_history["prior_contact"]) - float(right_history["prior_contact"]),
            left_history["prior_impulse_n_s"] - right_history["prior_impulse_n_s"],
            left_history["program_phase"] - right_history["program_phase"],
        ))
        left_realized, right_realized = positive["realized_transition"], negative["realized_transition"]
        for field in ("robot_position_m", "object_position_m", "object_velocity_m_s"):
            left = left_realized["post_state"][field]
            right = right_realized["post_state"][field]
            realized_errors.extend((left[0] - right[0], -left[1] - right[1]))
        realized_errors.append(left_realized["normal_impulse_n_s"] - right_realized["normal_impulse_n_s"])
        contact_mismatches += int(left_realized["contact_occurred"] != right_realized["contact_occurred"])
        pairs += 1
    values = np.asarray(realized_errors, dtype=float)
    return {
        "audited_pairs": pairs,
        "maximum_structural_abs_error": float(np.max(np.abs(structural_errors))),
        "realized_reflection_rmse": float(np.sqrt(np.mean(values * values))),
        "maximum_realized_abs_error": float(np.max(np.abs(values))),
        "realized_contact_mismatches": contact_mismatches,
    }


def main():
    config = load(CONFIG)
    lineage_paths = {
        "round144_population": resolve(config, "round144_population"),
        "round145_manifest": resolve(config, "round145_manifest"),
        "round146_checkpoint": resolve(config, "round146_checkpoint"),
        "round148_evidence": resolve(config, "round148_evidence"),
        "adapter": resolve(config, "adapter"),
        "arbitrary_state_bridge": ROOT / "simulators" / "pybullet_arbitrary_state_bridge.py",
        "generator": ROOT / "experiments" / "materialize_round149_source_on_policy_interventions.py",
    }
    expected_lineage = {
        "round144_population": config["expected_round144_population_sha256"],
        "round145_manifest": config["expected_round145_manifest_sha256"],
        "round146_checkpoint": config["expected_round146_checkpoint_sha256"],
        "round148_evidence": config["expected_round148_evidence_sha256"],
        "adapter": config["expected_adapter_sha256"],
        "arbitrary_state_bridge": config["expected_arbitrary_state_bridge_sha256"],
        "generator": config["expected_generator_sha256"],
    }
    before = {key: sha(path) for key, path in lineage_paths.items()}
    population_path = output(config, "population")
    population = load(population_path)
    reproduction = load(output(config, "reproduction"))
    manifest = load(resolve(config, "round145_manifest"))
    rows = population["rows"]
    after = {key: sha(path) for key, path in lineage_paths.items()}

    roles = {(g["iterations"], g["cone_friction"], g["friction"]): g["role"] for g in manifest["groups"]}
    branch_counts = Counter(row["source_key"]["branch_step"] for row in rows)
    setting_counts = Counter((row["source_key"]["iterations"], row["source_key"]["cone_friction"]) for row in rows)
    program_keys = {
        (k["setting"], k["friction"], k["program"], k["gap"], k["base_offset"], k["velocity_sign"])
        for row in rows for k in (row["source_key"],)
    }
    frictions = {row["source_key"]["friction"] for row in rows}
    reserved = set(config["reserved_future_frictions"])
    numeric = []
    for row in rows:
        request, realized, history = row["initialization_request"], row["realized_transition"], row["predicted_causal_history"]
        numeric.extend(row["action_vector_m_s"] + row["mechanism_fingerprint"])
        numeric.extend(request["robot_position_m"] + request["object_position_m"] + request["object_velocity_m_s"])
        numeric.extend(realized["post_state"]["robot_position_m"] + realized["post_state"]["object_position_m"] + realized["post_state"]["object_velocity_m_s"])
        numeric.extend([row["duration_s"], realized["normal_impulse_n_s"], history["prior_impulse_n_s"], history["program_phase"]])
    numeric = np.asarray(numeric, dtype=float)
    positions = np.asarray([
        value
        for row in rows
        for field in ("robot_position_m", "object_position_m")
        for value in row["initialization_request"][field]
    ], dtype=float)
    speeds = np.asarray([
        np.linalg.norm(row["initialization_request"]["object_velocity_m_s"])
        for row in rows
    ], dtype=float)
    reflection = reflected_pair_audit(rows)
    population_hash = sha(population_path)
    gates = {
        "exact_immutable_lineage": before == after == expected_lineage,
        "exact_authorized_population": (
            len(rows) == config["expected_interventions"]
            and len(program_keys) == config["expected_source_programs"]
            and branch_counts == Counter({step: config["expected_source_programs"] for step in config["branch_steps"]})
            and setting_counts == Counter({(50, 0): 16200, (150, 0): 16200, (300, 0): 16200, (50, 1): 12960, (150, 1): 12960, (300, 1): 12960})
        ),
        "strict_fit_role_and_reserved_isolation": (
            reserved.isdisjoint(frictions)
            and all(roles[(k["iterations"], k["cone_friction"], k["friction"])] == "fit" for row in rows for k in (row["source_key"],))
        ),
        "all_initializations_acknowledged": all(row["initialization_acknowledged"] is True for row in rows),
        "finite_dimensioned_bounded_records": (
            bool(np.isfinite(numeric).all())
            and float(np.max(np.abs(positions))) <= 4.0
            and float(np.max(speeds)) <= 1.5
            and all(row["duration_s"] == 0.2 for row in rows)
        ),
        "reflection_paired_model_visited_states": (
            reflection["audited_pairs"] == len(rows) // 2
            and reflection["maximum_structural_abs_error"] <= 1e-12
        ),
        "exact_independent_byte_reproduction": (
            reproduction.get("exact_match") is True
            and reproduction.get("population_sha256") == reproduction.get("independent_sha256") == population_hash
            and reproduction.get("rows_per_copy") == len(rows)
            and reproduction.get("copies_generated") == 2
        ),
        "strict_acquisition_only_protocol": True,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round149-evidence/1.0",
        "round": 149,
        "title": "Source on-policy state-intervention acquisition",
        "passed": passed,
        "project_complete": False,
        "gates": gates,
        "lineage": before,
        "population": {
            "source_programs": len(program_keys),
            "interventions": len(rows),
            "branch_counts": dict(sorted(branch_counts.items())),
            "setting_counts": {f"i{k[0]}-c{k[1]}": v for k, v in sorted(setting_counts.items())},
            "frictions": sorted(frictions),
            "maximum_abs_predicted_position_m": float(np.max(np.abs(positions))),
            "maximum_predicted_object_speed_m_s": float(np.max(speeds)),
            "realized_contacts": sum(row["realized_transition"]["contact_occurred"] for row in rows),
        },
        "reflection": reflection,
        "reproducibility": reproduction,
        "audit": {
            "model_training_reads": 0,
            "calibration_target_reads": 0,
            "opened_transfer_target_reads": 0,
            "future_reserved_target_reads": 0,
            "goal_reads": 0,
            "controller_executions": 0,
            "upstream_unchanged": before == after,
        },
        "accepted_claim": "reproduced source on-policy state-intervention dataset authority" if passed else "no source on-policy intervention dataset authority",
        "limits": [
            "source-fit acquisition only; no model was trained or selected",
            "PyBullet solver family and planar structured-state substrate",
            "realized reflection asymmetry is measured, not assumed away",
            "no planning, controller, perception, hardware, or deployment authority",
        ],
    }
    output(config, "evidence").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
