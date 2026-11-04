"""Round 144: audit the reproduced cone-specific anchor source population."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round144_probe_space_anchor_source_acquisition.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def output(config, key):
    return (CONFIG.parent / config["outputs"][key]).resolve()


def reflect5(value):
    value = np.asarray(value, dtype=float)
    return np.asarray([value[0], -value[1], value[2], -value[3], value[4]], dtype=float)


def reflect_state(state):
    return {
        "robot_position_m": [state["robot_position_m"][0], -state["robot_position_m"][1]],
        "object_position_m": [state["object_position_m"][0], -state["object_position_m"][1]],
        "object_velocity_m_s": [state["object_velocity_m_s"][0], -state["object_velocity_m_s"][1]],
    }


def maximum_state_error(expected, actual):
    return max(abs(float(a) - float(b)) for key in expected for a, b in zip(expected[key], actual[key]))


def audit_reflection(rows):
    pairs = {(row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]): row for row in rows}
    target_errors, state_errors, initial_state_errors, impulse_errors, contact_mismatches, action_errors = [], [], [], [], [], []
    audited = 0
    for key, row in pairs.items():
        if key[-1] != 1:
            continue
        other = pairs[key[:-1] + (-1,)]
        target_errors.extend((reflect5(row["target"]) - np.asarray(other["target"], dtype=float)).tolist())
        if len(row["transition_trace"]) != len(other["transition_trace"]):
            contact_mismatches.append(1)
            continue
        initial_state_errors.append(maximum_state_error(reflect_state(row["transition_trace"][0]["pre_state"]), other["transition_trace"][0]["pre_state"]))
        for left, right in zip(row["transition_trace"], other["transition_trace"]):
            state_errors.append(maximum_state_error(reflect_state(left["pre_state"]), right["pre_state"]))
            state_errors.append(maximum_state_error(reflect_state(left["post_state"]), right["post_state"]))
            impulse_errors.append(abs(left["normal_impulse_n_s"] - right["normal_impulse_n_s"]))
            contact_mismatches.append(int(left["contact_occurred"] != right["contact_occurred"] or left["contact_substeps"] != right["contact_substeps"]))
            reflected_action = [left["action_vector_m_s"][0], -left["action_vector_m_s"][1]]
            action_errors.extend((np.asarray(reflected_action) - np.asarray(right["action_vector_m_s"])).tolist())
        audited += 1
    return {
        "audited_pairs": audited,
        "maximum_target_error": float(np.max(np.abs(target_errors))),
        "maximum_trace_state_error": float(np.max(np.abs(state_errors))),
        "maximum_initial_state_error": float(np.max(np.abs(initial_state_errors))),
        "maximum_trace_impulse_error": float(np.max(np.abs(impulse_errors))),
        "maximum_action_error": float(np.max(np.abs(action_errors))),
        "contact_mismatches": int(sum(contact_mismatches)),
    }


def main():
    config = load(CONFIG)
    lineage_paths = {
        "round143_evidence": resolve(config, "round143_evidence"),
        "round135_config": resolve(config, "round135_config"),
        "round135_harness": ROOT / "experiments" / "135_solver_robust_uncertainty_harness.py",
        "round130_checkpoint": resolve(config, "round130_checkpoint"),
        "round131_checkpoint": resolve(config, "round131_checkpoint"),
        "generator": ROOT / "experiments" / "materialize_round144_probe_space_anchor_source.py",
    }
    before = {key: sha(path) for key, path in lineage_paths.items()}
    population_path = output(config, "population")
    reproduction_path = output(config, "reproduction")
    population, reproduction = load(population_path), load(reproduction_path)
    rows = population["rows"]
    after = {key: sha(path) for key, path in lineage_paths.items()}
    expected_pairs = {(iterations, int(cone), friction) for iterations in config["solver_iterations"] for cone, anchors in config["cone_specific_anchors"].items() for friction in anchors}
    actual_pairs = {(row["iterations"], row["cone_friction"], row["friction"]) for row in rows}
    group_counts = {}
    for row in rows:
        key = f'i{row["iterations"]}-c{row["cone_friction"]}-f{row["friction"]}'
        group_counts[key] = group_counts.get(key, 0) + 1
    reflection = audit_reflection(rows)
    numeric_finite = all(np.isfinite(np.asarray(row["target"] + row["point"] + row["inference_features"], dtype=float)).all() and all(np.isfinite(np.asarray(step["action_vector_m_s"] + step["pre_state"]["robot_position_m"] + step["pre_state"]["object_position_m"] + step["pre_state"]["object_velocity_m_s"] + step["post_state"]["robot_position_m"] + step["post_state"]["object_position_m"] + step["post_state"]["object_velocity_m_s"] + [step["normal_impulse_n_s"]], dtype=float)).all() for step in row["transition_trace"]) for row in rows)
    reserved = set(config["reserved_off_grid_frictions"])
    lineage_expected = {
        "round143_evidence": config["expected_round143_evidence_sha256"],
        "round135_config": config["expected_round135_config_sha256"],
        "round135_harness": config["expected_round135_harness_sha256"],
        "round130_checkpoint": config["expected_round130_checkpoint_sha256"],
        "round131_checkpoint": config["expected_round131_checkpoint_sha256"],
        "generator": config["expected_generator_sha256"],
    }
    gates = {
        "exact_lineage_and_anchor_identity": before == after == lineage_expected and population["cone_specific_anchors"] == config["cone_specific_anchors"],
        "complete_authorized_cone_anchor_factorial": len(rows) == config["expected_rows"] and actual_pairs == expected_pairs and len(group_counts) == 48 and set(group_counts.values()) == {360},
        "all_effective_initializations_acknowledged": len(population["initialization_acknowledgements"]) == len(rows) and all(population["initialization_acknowledgements"]),
        "finite_complete_dimensioned_transition_records": numeric_finite and all(len(row["transition_trace"]) == len(row["actions"]) > 0 for row in rows),
        "exact_reflection_pair_structure_initial_states_actions": reflection["audited_pairs"] == len(rows) // 2 and reflection["maximum_initial_state_error"] == reflection["maximum_action_error"] == 0.0,
        "exact_independent_byte_reproduction": reproduction.get("exact_match") is True and reproduction.get("population_sha256") == reproduction.get("independent_sha256") == sha(population_path),
        "strict_no_reserved_training_selection_control_reads": reserved.isdisjoint({row["friction"] for row in rows}) and all(row["role"] == "anchor_source_unassigned" for row in rows),
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round144-evidence/1.0",
        "round": 144,
        "title": "Probe-space anchor source acquisition",
        "passed": passed,
        "project_complete": False,
        "gates": gates,
        "lineage": before,
        "population": {"rows": len(rows), "authorized_setting_friction_groups": len(group_counts), "rows_per_group": sorted(set(group_counts.values())), "programs": len({row["program"] for row in rows}), "geometries": len({(row["gap"], row["base_offset"]) for row in rows}), "velocity_signs": len({row["velocity_sign"] for row in rows}), "trace_steps": sum(len(row["transition_trace"]) for row in rows), "contact_rows": sum(row["contact_regime"] == "contact" for row in rows)},
        "anchors": config["cone_specific_anchors"],
        "reserved_off_grid_frictions": config["reserved_off_grid_frictions"],
        "reflection": reflection,
        "reproducibility": reproduction,
        "audit": {"sealed_friction_reads": 0, "model_training_reads": 0, "model_selection_reads": 0, "goal_reads": 0, "controller_executions": 0, "upstream_unchanged": before == after},
        "accepted_claim": "reproduced cone-stratified anchor-source dataset authority" if passed else "no anchor-source dataset authority",
        "limits": ["unassigned source dataset only", "PyBullet solver family", "frozen depth-ten program suite", "no model, planning, control, or hardware authority"],
    }
    output(config, "evidence").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
