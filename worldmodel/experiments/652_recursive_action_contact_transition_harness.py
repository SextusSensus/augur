from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.nonlocal_tetrahedral_chain_contract import canonical
from src.recursive_action_contact_transition import (
    RecursiveActionContactTransitionError,
    compile_recursive_action_contact_transitions,
)

SEAL = ROOT / "data/round-651-packaging-regression-seal-evidence.json"
G1 = ROOT / "data/round-652-multistep-physical-belief-rollout-contract-evidence.json"
G2 = ROOT / "data/round-652-multistep-belief-reconciliation-evidence.json"
G3 = ROOT / "data/round-652-multistep-geometry-jacobian-evidence.json"
G4 = ROOT / "data/round-652-multistep-coupled-operator-evidence.json"
D = ROOT / "examples/round652_multistep_physical_belief_rollout"
ROLLOUT = D / "rollout-contract.json"
BELIEF = D / "belief-reconciliation-input.json"
GEOMETRY = D / "geometry-jacobian-policy.json"
OPERATOR = D / "coupled-operator-policy.json"
POLICY = D / "recursive-transition-policy.json"
MESH = ROOT / "examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json"
SCENE = ROOT / "examples/round649_multibody_contact_graph/multibody-scene.json"
S649 = ROOT / "data/round-649-packaging-regression-seal-evidence.json"
ACTION = ROOT / "examples/round650_embodied_action_planning/actuator-action.json"


def compile_transition(policy: Path = POLICY, gate4: Path = G4) -> dict:
    return compile_recursive_action_contact_transitions(
        SEAL, G1, G2, G3, gate4, ROLLOUT, BELIEF, GEOMETRY, OPERATOR,
        policy, MESH, SCENE, S649, ACTION
    )


def main() -> int:
    result = compile_transition()
    rows = result["edge_records"]
    checks: list[dict] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check(
        "gate4_identity_replayed",
        result["gate_4_evidence_identity"]
        == "d445a4c1f5456df7b67c59ee6dfbae121eee5187598d9140d60a7731d34698fa",
    )
    check(
        "complete_recursive_tree_materialized",
        result["edge_count"] == 39
        and result["complete_state_count"] == 40
        and result["complete_recursive_tree_materialized"],
    )
    check(
        "parent_local_geometry_and_operator_rebuilt",
        result["parent_local_physics_rebuilt_on_every_edge"]
        and all(r["parent_geometry_rebuilt"] and r["parent_operator_rebuilt"] for r in rows),
    )
    action_counts = {a: sum(r["edge_action_id"] == a for r in rows) for a in ("reverse", "hold", "forward")}
    check("balanced_three_action_expansion", action_counts == {"reverse": 13, "hold": 13, "forward": 13})
    root_children = [r for r in rows if r["parent_node_index"] == 0]
    root_velocities = {
        tuple(np.round(r["complete_child_state"]["rigid_linear_velocity_m_s"], 12))
        for r in root_children
    }
    check("root_actions_produce_distinct_physical_states", len(root_children) == 3 and len(root_velocities) == 3)
    required_events = {
        "free_separated", "immediate_active_contact", "separating_from_contact",
        "sustained_grazing_contact", "within_step_contact",
    }
    check(
        "measured_contact_event_regimes_exercised",
        set(result["event_classification_counts"]) == required_events
        and sum(result["event_classification_counts"].values()) == 39,
    )
    responding = [r for r in rows if r["contact_response_solved"]]
    check(
        "active_contact_responses_are_nontrivial",
        len(responding) == result["contact_response_count"] == 9
        and all(r["response_velocity_delta_norm_m_s"] > 0 for r in responding),
    )
    mu = json.loads(POLICY.read_text())["environment_friction_coefficient"]
    check(
        "contact_impulses_are_unilateral_and_inside_friction_cone",
        all(
            r["environment_contact_impulse_frame_n_s"][0] >= -1e-12
            and np.linalg.norm(r["environment_contact_impulse_frame_n_s"][1:])
            <= mu * r["environment_contact_impulse_frame_n_s"][0] + 1e-10
            for r in responding
        ),
    )
    check(
        "terminal_nonpenetration_and_separation_preserved",
        result["minimum_terminal_environment_gap_m"] >= -1e-8
        and result["minimum_terminal_interbody_gap_m"] >= 1e-4,
    )
    check(
        "deformable_volume_and_orientation_preserved",
        result["minimum_terminal_element_volume_m3"] >= 0.1
        and result["maximum_orientation_norm_error"] <= 1e-12,
    )
    check(
        "fresh_observation_reconciled_once_within_bounds",
        result["fresh_observation_reconciliation_count"] == 1
        and result["maximum_fresh_position_correction_norm_m"] <= 2e-5
        and result["maximum_fresh_velocity_correction_norm_m_s"] <= 0.02
        and [r["node_index"] for r in rows if r["fresh_observation_applied"]] == [7],
    )
    state_fields = {
        "state_sequence", "timestamp_s", "deformable_position_m", "deformable_velocity_m_s",
        "rigid_center_m", "rigid_linear_velocity_m_s", "rigid_angular_velocity_rad_s",
        "rigid_orientation_quaternion_wxyz",
    }
    check(
        "every_child_contains_complete_machine_readable_state",
        all(set(r["complete_child_state"]) == state_fields for r in rows),
    )
    check(
        "every_recursive_edge_has_unique_content_receipt",
        len({r["recursive_transition_receipt_id"] for r in rows}) == 39,
    )
    check(
        "deterministic_recursive_tree_receipt",
        compile_transition()["recursive_action_contact_tree_receipt_id"]
        == result["recursive_action_contact_tree_receipt_id"],
    )

    with tempfile.TemporaryDirectory(prefix="wm652-g5-") as temp:
        td = Path(temp)
        output = td / "nested/transitions.json"
        args = [
            sys.executable, str(ROOT / "build_recursive_action_contact_transitions.py"),
            "--seal", str(SEAL), "--gate1", str(G1), "--gate2", str(G2),
            "--gate3", str(G3), "--gate4", str(G4), "--rollout", str(ROLLOUT),
            "--belief-input", str(BELIEF), "--geometry-policy", str(GEOMETRY),
            "--operator-policy", str(OPERATOR), "--transition-policy", str(POLICY),
            "--mesh", str(MESH), "--scene", str(SCENE), "--round649-seal", str(S649),
            "--action", str(ACTION), "--output", str(output),
        ]
        run = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=180)
        cli_result = json.loads(output.read_text()) if output.is_file() else {}
        check(
            "source_cli_materializes_identical_recursive_tree",
            run.returncode == 0
            and cli_result.get("recursive_action_contact_tree_receipt_id")
            == result["recursive_action_contact_tree_receipt_id"],
        )

        source_policy = json.loads(POLICY.read_text())
        mutations = (
            lambda x: x.__setitem__("step_duration_s", 0.01),
            lambda x: x["action_scales"].__setitem__("forward", 2.0),
            lambda x: x.__setitem__("environment_friction_coefficient", -0.1),
            lambda x: x.__setitem__("fresh_observation_node_index", 8),
            lambda x: x["modalities"].__setitem__("video_input", True),
            lambda x: x["authority"].__setitem__("hardware_dispatch_permitted", True),
            lambda x: x["authority"].__setitem__("physical_execution_authorized", True),
        )
        refused = []
        for index, mutation in enumerate(mutations):
            candidate = copy.deepcopy(source_policy)
            mutation(candidate)
            candidate_path = td / f"mutation-{index}.json"
            candidate_path.write_bytes(canonical(candidate))
            try:
                compile_transition(candidate_path)
                refused.append(False)
            except (RecursiveActionContactTransitionError, ValueError, OSError):
                refused.append(True)
        bad_gate = json.loads(G4.read_text())
        bad_gate["evidence_identity"] = "0" * 64
        bad_gate_path = td / "bad-gate4.json"
        bad_gate_path.write_bytes(canonical(bad_gate))
        try:
            compile_transition(POLICY, bad_gate_path)
            refused.append(False)
        except (RecursiveActionContactTransitionError, ValueError, OSError):
            refused.append(True)
        check(
            "policy_modality_authority_and_predecessor_tampering_refused",
            all(refused)
            and not any(
                result[key]
                for key in (
                    "visual_processing_performed", "training_executed", "hardware_dispatch_performed",
                    "safety_approval_received", "deployment_approved", "physical_execution_authorized",
                )
            ),
        )

    passed = sum(c["passed"] for c in checks)
    evidence = {
        "schema": "worldmodel.round652.recursive-action-contact-transition-evidence.v1",
        "round": 652,
        "gate": 5,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_4_evidence_identity": result["gate_4_evidence_identity"],
        "recursive_action_contact_tree_receipt_id": result["recursive_action_contact_tree_receipt_id"],
        "edge_count": result["edge_count"],
        "complete_state_count": result["complete_state_count"],
        "event_classification_counts": result["event_classification_counts"],
        "contact_response_count": result["contact_response_count"],
        "fresh_observation_reconciliation_count": result["fresh_observation_reconciliation_count"],
        "minimum_terminal_environment_gap_m": result["minimum_terminal_environment_gap_m"],
        "minimum_terminal_interbody_gap_m": result["minimum_terminal_interbody_gap_m"],
        "minimum_terminal_element_volume_m3": result["minimum_terminal_element_volume_m3"],
        "maximum_orientation_norm_error": result["maximum_orientation_norm_error"],
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-652-recursive-action-contact-transition-evidence.json").write_bytes(canonical(evidence))
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
