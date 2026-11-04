from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.action_conditioned_coupled_transition import _solve
from src.fresh_complete_branch_transition import _advance_orientation
from src.fresh_multibody_contact_jacobian import _operator
from src.fresh_multibody_coupled_operator import _assemble
from src.multibody_actuator_action_injection import compile_multibody_actuator_action
from src.multistep_belief_reconciliation import compile_multistep_belief_reconciliation
from src.multistep_physical_belief_rollout_contract import compile_multistep_physical_belief_rollout_contract
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical, _volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle
from src.recursive_action_contact_transition import compile_recursive_action_contact_transitions

GATE5_IDENTITY = "596ed87d2a360e409deca3f6559a55c8117c314cfa9dc7b5ad5c0f85dcd1a605"
GATE5_RECEIPT = "3994ddffd34bc121452dfb1162179ae7f04f086cd912fe4add474e3be8c116c3"


class RecursiveBoundedUncertaintyPruningError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise RecursiveBoundedUncertaintyPruningError("JSON root differs")
    return value


def _verified_gate5(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round652.recursive-action-contact-transition-evidence.v1"
        or value.get("round") != 652
        or value.get("gate") != 5
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE5_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("recursive_action_contact_tree_receipt_id") != GATE5_RECEIPT
        or value.get("physical_execution_authorized") is not False
    ):
        raise RecursiveBoundedUncertaintyPruningError("Gate 5 evidence differs")
    return value


def compile_recursive_bounded_uncertainty_pruning(
    seal: Path,
    gate1: Path,
    gate2: Path,
    gate3: Path,
    gate4: Path,
    gate5: Path,
    rollout: Path,
    belief_input: Path,
    geometry_policy: Path,
    operator_policy: Path,
    transition_policy: Path,
    uncertainty_policy: Path,
    mesh_path: Path,
    scene_path: Path,
    round649_seal: Path,
    action_path: Path,
    require_reference_replay: bool = True,
) -> dict[str, Any]:
    _verified_gate5(gate5)
    nominal = compile_recursive_action_contact_transitions(
        seal, gate1, gate2, gate3, gate4, rollout, belief_input, geometry_policy,
        operator_policy, transition_policy, mesh_path, scene_path, round649_seal, action_path
    )
    if require_reference_replay and nominal["recursive_action_contact_tree_receipt_id"] != GATE5_RECEIPT:
        raise RecursiveBoundedUncertaintyPruningError("Gate 5 tree replay differs")
    plan = compile_multistep_physical_belief_rollout_contract(seal, rollout)
    beliefs = compile_multistep_belief_reconciliation(seal, gate1, rollout, belief_input)
    policy = _load(uncertainty_policy)
    expected = {
        "schema": "worldmodel.recursive-bounded-uncertainty-pruning-policy.v1",
        "policy_id": "round652-five-axis-physical-corner-propagation",
        "gate_5_evidence_identity": GATE5_IDENTITY,
        "corner_axes": {
            "rigid_center_x_offset_m": [-2e-7, 2e-7],
            "rigid_center_y_offset_m": [-2e-7, 2e-7],
            "rigid_center_z_offset_m": [-5e-9, 5e-9],
            "rigid_normal_velocity_offset_m_s": [-2e-4, 2e-4],
            "actuator_gain": [.98, 1.02],
        },
        "corner_policy": "exhaustive_cartesian_endpoints_with_constant_corner_identity_along_ancestry",
        "fresh_observation_policy": "recenter_same_declared_measurement_corner_at_node_7",
        "robust_feasibility": "every_declared_corner_must_satisfy_every_hard_constraint",
        "pruning": "only_explicit_corner_hard_constraint_violations_then_all_descendants",
        "hard_constraints": {
            "maximum_environment_penetration_m": 1e-8,
            "minimum_interbody_gap_m": 1e-4,
            "minimum_element_volume_m3": .1,
            "maximum_orientation_norm_error": 1e-12,
            "maximum_rigid_linear_speed_m_s": 48.9913,
        },
        "modalities": {"image_input": False, "image_output": False, "video_input": False, "video_output": False},
        "authority": AUTHORITY,
    }
    if policy != expected:
        raise RecursiveBoundedUncertaintyPruningError("uncertainty policy differs")

    axes = list(policy["corner_axes"])
    corners = [dict(zip(axes, values)) for values in itertools.product(*(policy["corner_axes"][a] for a in axes))]
    if len(corners) != 32 or len({canonical(c) for c in corners}) != 32:
        raise RecursiveBoundedUncertaintyPruningError("corner enumeration differs")
    for index, corner in enumerate(corners):
        corner["corner_index"] = index
        corner["corner_id"] = hashlib.sha256(canonical(corner)).hexdigest()[:16]

    mesh = _load(mesh_path)
    scene = _load(scene_path)
    masses = {x["node_id"]: float(x["mass_kg"]) for x in mesh["nodes"]}
    rigid = next(x for x in scene["bodies"] if x["body_id"] == "rigid:sphere")
    inertia = np.array(rigid["body_inertia_kg_m2"], float)
    tau = np.array(compile_multibody_actuator_action(round649_seal, scene_path, action_path)["generalized_force_n_and_n_m"], float)
    beliefs_by_index = {x["node_index"]: x["complete_belief_state"] for x in beliefs["belief_records"]}
    transition = _load(transition_policy)
    h = float(transition["step_duration_s"])
    plane_n = np.array([0., 0., -1.])
    plane_velocity = 40. * plane_n
    face_ids = ["n1", "n2", "n3"]
    root_time = float(beliefs_by_index[0]["timestamp_s"])
    hard = policy["hard_constraints"]

    states: dict[int, list[dict[str, Any]]] = {0: []}
    for corner in corners:
        state = json.loads(json.dumps(beliefs_by_index[0]))
        offsets = np.array([
            corner["rigid_center_x_offset_m"], corner["rigid_center_y_offset_m"],
            corner["rigid_center_z_offset_m"],
        ])
        state["rigid_center_m"] = (np.array(state["rigid_center_m"], float) + offsets).tolist()
        state["rigid_linear_velocity_m_s"] = (
            np.array(state["rigid_linear_velocity_m_s"], float) + corner["rigid_normal_velocity_offset_m_s"] * plane_n
        ).tolist()
        states[0].append(state)

    node_records: list[dict[str, Any]] = []
    pruned: dict[int, dict[str, Any]] = {}
    transition_count = 0
    for node in plan["nodes"][1:]:
        node_index = node["node_index"]
        parent_index = node["parent_node_index"]
        if parent_index in pruned:
            ancestor = pruned[parent_index]["pruning_ancestor_node_index"]
            record = {
                "node_id": node["node_id"], "node_index": node_index,
                "parent_node_index": parent_index, "action_path": node["action_path"],
                "status": "descendant_pruned_by_ancestry", "corner_count": 0,
                "pruning_ancestor_node_index": ancestor,
                "pruning_ancestor_receipt_id": pruned[parent_index]["pruning_ancestor_receipt_id"],
                "explicit_constraint_violations": [],
            }
            record["uncertainty_node_receipt_id"] = hashlib.sha256(canonical(record)).hexdigest()
            pruned[node_index] = record
            node_records.append(record)
            continue

        child_states: list[dict[str, Any]] = []
        summaries: list[dict[str, Any]] = []
        for corner, parent in zip(corners, states[parent_index]):
            nodes = {x: np.array(v, float) for x, v in parent["deformable_position_m"].items()}
            velocities = {x: np.array(v, float) for x, v in parent["deformable_velocity_m_s"].items()}
            center = np.array(parent["rigid_center_m"], float)
            rigid_velocity = np.array(parent["rigid_linear_velocity_m_s"], float)
            omega = np.array(parent["rigid_angular_velocity_rad_s"], float)
            quaternion = np.array(parent["rigid_orientation_quaternion_wxyz"], float)
            witness, barycentric, _ = closest_point_triangle(center.tolist(), *(nodes[x].tolist() for x in face_ids))
            witness = np.array(witness, float)
            barycentric = np.array(barycentric, float)
            plane_offset = -.27 + 40. * (float(parent["timestamp_s"]) - root_time)
            environment_gap = float(plane_n @ center - plane_offset - .1)
            jacobian, bias, _ = _operator(nodes, center, face_ids, barycentric, .1, plane_n, plane_velocity)
            _, effective, _, _ = _assemble(nodes, masses, mesh["elements"], rigid["mass_kg"], inertia, h, 2000.)
            compliance = np.linalg.inv(effective)
            generalized_velocity = np.r_[
                np.concatenate([velocities[x] for x in sorted(velocities)]), rigid_velocity, omega
            ]
            action = node["action_path"][-1]
            action_scale = transition["action_scales"][action] * corner["actuator_gain"]
            trial = generalized_velocity + h * (compliance @ (action_scale * tau))
            trial_contact_velocity = jacobian @ trial + bias
            active = environment_gap <= transition["active_contact_gap_tolerance_m"] and trial_contact_velocity[0] < -transition["approach_velocity_tolerance_m_s"]
            within = environment_gap > transition["active_contact_gap_tolerance_m"] and environment_gap + h * trial_contact_velocity[0] < 0
            if active or within:
                solution = _solve(jacobian[:3], bias[:3], trial, compliance, np.array([transition["environment_friction_coefficient"]]))
                trial = trial + solution["delta"]
            deformable_velocity = trial[:21].reshape(7, 3)
            next_rigid_velocity = trial[21:24]
            next_omega = trial[24:27]
            state = {
                "state_sequence": node["state_sequence"], "timestamp_s": node["timestamp_s"],
                "deformable_position_m": {x: (nodes[x] + h * deformable_velocity[i]).tolist() for i, x in enumerate(sorted(nodes))},
                "deformable_velocity_m_s": {x: deformable_velocity[i].tolist() for i, x in enumerate(sorted(nodes))},
                "rigid_center_m": (center + h * next_rigid_velocity).tolist(),
                "rigid_linear_velocity_m_s": next_rigid_velocity.tolist(),
                "rigid_angular_velocity_rad_s": next_omega.tolist(),
                "rigid_orientation_quaternion_wxyz": _advance_orientation(quaternion, next_omega, h).tolist(),
            }
            if node_index == 7:
                observed = json.loads(json.dumps(beliefs_by_index[7]))
                observed["rigid_center_m"] = (
                    np.array(observed["rigid_center_m"], float)
                    + np.array([corner["rigid_center_x_offset_m"], corner["rigid_center_y_offset_m"], corner["rigid_center_z_offset_m"]])
                ).tolist()
                observed["rigid_linear_velocity_m_s"] = (
                    np.array(observed["rigid_linear_velocity_m_s"], float)
                    + corner["rigid_normal_velocity_offset_m_s"] * plane_n
                ).tolist()
                state["rigid_center_m"] = observed["rigid_center_m"]
                state["rigid_linear_velocity_m_s"] = observed["rigid_linear_velocity_m_s"]
            positions = {x: np.array(v, float) for x, v in state["deformable_position_m"].items()}
            child_center = np.array(state["rigid_center_m"], float)
            child_witness, _, _ = closest_point_triangle(child_center.tolist(), *(positions[x].tolist() for x in face_ids))
            interbody_gap = float(np.linalg.norm(child_center - np.array(child_witness)) - .1)
            child_plane = -.27 + 40. * (float(state["timestamp_s"]) - root_time)
            child_environment_gap = float(plane_n @ child_center - child_plane - .1)
            volumes = [_volume([state["deformable_position_m"][x] for x in element["node_ids"]]) for element in mesh["elements"]]
            orientation_error = abs(float(np.dot(state["rigid_orientation_quaternion_wxyz"], state["rigid_orientation_quaternion_wxyz"])) - 1.)
            speed = float(np.linalg.norm(state["rigid_linear_velocity_m_s"]))
            violations = []
            if child_environment_gap < -hard["maximum_environment_penetration_m"]:
                violations.append("maximum_environment_penetration_m")
            if interbody_gap < hard["minimum_interbody_gap_m"]:
                violations.append("minimum_interbody_gap_m")
            if min(volumes) < hard["minimum_element_volume_m3"]:
                violations.append("minimum_element_volume_m3")
            if orientation_error > hard["maximum_orientation_norm_error"]:
                violations.append("maximum_orientation_norm_error")
            if speed > hard["maximum_rigid_linear_speed_m_s"]:
                violations.append("maximum_rigid_linear_speed_m_s")
            summary = {
                "corner_index": corner["corner_index"], "corner_id": corner["corner_id"],
                "terminal_environment_gap_m": child_environment_gap,
                "terminal_interbody_gap_m": interbody_gap,
                "minimum_element_volume_m3": min(volumes),
                "orientation_norm_error": orientation_error,
                "rigid_linear_speed_m_s": speed,
                "explicit_constraint_violations": violations,
            }
            summary["corner_transition_receipt_id"] = hashlib.sha256(canonical(summary)).hexdigest()
            summaries.append(summary)
            child_states.append(state)
            transition_count += 1

        violating = [s for s in summaries if s["explicit_constraint_violations"]]
        status = "pruned_explicit_hard_constraint_violation" if violating else "robustly_feasible"
        record = {
            "node_id": node["node_id"], "node_index": node_index,
            "parent_node_index": parent_index, "action_path": node["action_path"],
            "status": status, "corner_count": 32,
            "corner_transition_receipt_ids": [s["corner_transition_receipt_id"] for s in summaries],
            "explicit_constraint_violations": sorted({v for s in violating for v in s["explicit_constraint_violations"]}),
            "violating_corner_indices": [s["corner_index"] for s in violating],
            "environment_gap_interval_m": [min(s["terminal_environment_gap_m"] for s in summaries), max(s["terminal_environment_gap_m"] for s in summaries)],
            "interbody_gap_interval_m": [min(s["terminal_interbody_gap_m"] for s in summaries), max(s["terminal_interbody_gap_m"] for s in summaries)],
            "rigid_linear_speed_interval_m_s": [min(s["rigid_linear_speed_m_s"] for s in summaries), max(s["rigid_linear_speed_m_s"] for s in summaries)],
        }
        if violating:
            record["pruning_ancestor_node_index"] = node_index
        record["uncertainty_node_receipt_id"] = hashlib.sha256(canonical(record)).hexdigest()
        if violating:
            record["pruning_ancestor_receipt_id"] = record["uncertainty_node_receipt_id"]
            pruned[node_index] = record
        else:
            states[node_index] = child_states
        node_records.append(record)

    explicit = [r for r in node_records if r["status"] == "pruned_explicit_hard_constraint_violation"]
    descendants = [r for r in node_records if r["status"] == "descendant_pruned_by_ancestry"]
    feasible = [r for r in node_records if r["status"] == "robustly_feasible"]
    nominal_by_node = {r["node_index"]: r for r in nominal["edge_records"]}
    nominal_outside_corner_hull = []
    for record in node_records:
        if "environment_gap_interval_m" not in record:
            continue
        nominal_record = nominal_by_node[record["node_index"]]
        if not (
            record["environment_gap_interval_m"][0] <= nominal_record["terminal_environment_gap_m"] <= record["environment_gap_interval_m"][1]
            and record["interbody_gap_interval_m"][0] <= nominal_record["terminal_interbody_gap_m"] <= record["interbody_gap_interval_m"][1]
        ):
            nominal_outside_corner_hull.append(record["node_index"])
    output = {
        "schema": "worldmodel.recursive-bounded-uncertainty-pruning.v1",
        "status": "bounded_uncertainty_propagated_and_infeasibility_pruned",
        "gate_5_evidence_identity": GATE5_IDENTITY,
        "recursive_action_contact_tree_receipt_id": nominal["recursive_action_contact_tree_receipt_id"],
        "policy_id": policy["policy_id"],
        "uncertainty_axis_count": 5,
        "corners_per_evaluated_node": 32,
        "corner_definitions": corners,
        "node_records": node_records,
        "evaluated_node_count": len(feasible) + len(explicit),
        "corner_transition_count": transition_count,
        "robustly_feasible_node_count": len(feasible),
        "explicitly_pruned_node_count": len(explicit),
        "ancestry_pruned_descendant_count": len(descendants),
        "retained_leaf_node_indices": [r["node_index"] for r in feasible if next(n for n in plan["nodes"] if n["node_index"] == r["node_index"])["depth"] == 3],
        "nominal_outside_endpoint_corner_hull_node_indices": nominal_outside_corner_hull,
        "continuous_interval_containment_claimed": False,
        "all_pruning_has_explicit_constraint_or_bound_ancestor": all(r["explicit_constraint_violations"] or r["status"] == "descendant_pruned_by_ancestry" for r in node_records if r["status"] != "robustly_feasible"),
        "all_ancestry_preserved": all(r["parent_node_index"] == plan["nodes"][r["node_index"]]["parent_node_index"] for r in node_records),
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    output["recursive_bounded_uncertainty_receipt_id"] = hashlib.sha256(canonical(output)).hexdigest()
    return output
