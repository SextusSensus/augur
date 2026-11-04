from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.fresh_multibody_contact_jacobian import _operator
from src.multistep_belief_reconciliation import (
    MultistepBeliefReconciliationError,
    compile_multistep_belief_reconciliation,
)
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle

GATE2_IDENTITY = "7d527ee96b0012b78e4eddf3dee601184de745faf30882227177b0f25c685063"
GATE2_RECEIPT = "354db230ef6b6260a03500176d5dc05ad4fc579143439434cf1742515b6862ef"


class MultistepGeometryJacobianError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MultistepGeometryJacobianError("JSON root must be an object")
    return value


def _verified_gate2(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round652.multistep-belief-reconciliation-evidence.v1"
        or value.get("round") != 652
        or value.get("gate") != 2
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE2_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("multistep_belief_reconciliation_receipt_id") != GATE2_RECEIPT
        or value.get("physical_execution_authorized") is not False
    ):
        raise MultistepGeometryJacobianError("Gate 2 evidence differs")
    return value


def _frame_components(frame: dict[str, Any], velocity: np.ndarray) -> np.ndarray:
    basis = np.array([frame["normal"], frame["tangent_1"], frame["tangent_2"]], dtype=float)
    return basis @ velocity


def compile_multistep_geometry_jacobian(
    seal_path: Path,
    gate1_evidence_path: Path,
    gate2_evidence_path: Path,
    rollout_contract_path: Path,
    belief_input_path: Path,
    policy_path: Path,
) -> dict[str, Any]:
    gate2 = _verified_gate2(gate2_evidence_path)
    try:
        beliefs = compile_multistep_belief_reconciliation(
            seal_path, gate1_evidence_path, rollout_contract_path, belief_input_path
        )
    except MultistepBeliefReconciliationError as error:
        raise MultistepGeometryJacobianError(str(error)) from error
    if beliefs["multistep_belief_reconciliation_receipt_id"] != gate2["multistep_belief_reconciliation_receipt_id"]:
        raise MultistepGeometryJacobianError("Gate 2 replay differs")
    policy = _load(policy_path)
    required = {"schema", "policy_id", "gate_2_evidence_identity", "interbody_contact", "environment_contact", "jacobian", "modalities", "authority"}
    if set(policy) != required or policy["schema"] != "worldmodel.multistep-geometry-jacobian-policy.v1" or policy["policy_id"] != "round652-two-contact-relinearization-at-all-belief-nodes":
        raise MultistepGeometryJacobianError("policy fields differ")
    if policy["gate_2_evidence_identity"] != GATE2_IDENTITY or policy["authority"] != AUTHORITY or policy["modalities"] != {"image_input": False, "image_output": False, "video_input": False, "video_output": False}:
        raise MultistepGeometryJacobianError("policy identity, modality, or authority differs")
    inter = policy["interbody_contact"]
    environment = policy["environment_contact"]
    jacobian_policy = policy["jacobian"]
    if inter != {"contact_id": "interbody:sphere--chain-face", "deformable_face_node_ids": ["n1", "n2", "n3"], "rigid_radius_m": 0.1, "allowed_closest_features": ["face", "edge_01"], "minimum_signed_gap_m": 0.001}:
        raise MultistepGeometryJacobianError("interbody policy differs")
    if environment != {"contact_id": "environment:sphere--moving-ceiling", "normal": [0.0, 0.0, -1.0], "plane_offset_at_root_m": -0.27, "plane_offset_velocity_m_s": 40.0, "maximum_absolute_signed_gap_m": 1e-12}:
        raise MultistepGeometryJacobianError("environment policy differs")
    if jacobian_policy != {"shape": [6, 27], "required_rank": 6, "maximum_velocity_closure_error_m_s": 1e-10, "maximum_frame_orthonormality_error": 1e-12, "maximum_frame_determinant_error": 1e-12}:
        raise MultistepGeometryJacobianError("Jacobian policy differs")

    plane_normal = np.array(environment["normal"], dtype=float)
    plane_velocity = environment["plane_offset_velocity_m_s"] * plane_normal
    root_timestamp = beliefs["belief_records"][0]["complete_belief_state"]["timestamp_s"]
    records: list[dict[str, Any]] = []
    features: dict[str, int] = {}
    closure_errors: list[float] = []
    for belief in beliefs["belief_records"]:
        state = belief["complete_belief_state"]
        positions = {node: np.array(value, dtype=float) for node, value in state["deformable_position_m"].items()}
        velocities = {node: np.array(value, dtype=float) for node, value in state["deformable_velocity_m_s"].items()}
        center = np.array(state["rigid_center_m"], dtype=float)
        rigid_velocity = np.array(state["rigid_linear_velocity_m_s"], dtype=float)
        omega = np.array(state["rigid_angular_velocity_rad_s"], dtype=float)
        face_ids = inter["deformable_face_node_ids"]
        witness, barycentric, feature = closest_point_triangle(center.tolist(), *(positions[node].tolist() for node in face_ids))
        witness_array = np.array(witness, dtype=float)
        barycentric_array = np.array(barycentric, dtype=float)
        delta = center - witness_array
        distance = float(np.linalg.norm(delta))
        if distance <= inter["rigid_radius_m"] or feature not in inter["allowed_closest_features"]:
            raise MultistepGeometryJacobianError("interbody geometry domain differs")
        interbody_normal = delta / distance
        interbody_gap = distance - inter["rigid_radius_m"]
        plane_offset = environment["plane_offset_at_root_m"] + environment["plane_offset_velocity_m_s"] * (state["timestamp_s"] - root_timestamp)
        environment_gap = float(plane_normal @ center - plane_offset - inter["rigid_radius_m"])
        if interbody_gap < inter["minimum_signed_gap_m"] or abs(environment_gap) > environment["maximum_absolute_signed_gap_m"]:
            raise MultistepGeometryJacobianError("signed gap differs")
        matrix, bias, frames = _operator(positions, center, face_ids, barycentric_array, inter["rigid_radius_m"], plane_normal, plane_velocity)
        rank = int(np.linalg.matrix_rank(matrix))
        if list(matrix.shape) != jacobian_policy["shape"] or rank != jacobian_policy["required_rank"]:
            raise MultistepGeometryJacobianError("Jacobian shape or rank differs")
        qdot = np.r_[np.concatenate([velocities[node] for node in sorted(velocities)]), rigid_velocity, omega]
        environment_offset = -inter["rigid_radius_m"] * plane_normal
        environment_relative_velocity = rigid_velocity + np.cross(omega, environment_offset) - plane_velocity
        face_velocity = sum(barycentric_array[i] * velocities[node] for i, node in enumerate(face_ids))
        interbody_offset = -inter["rigid_radius_m"] * interbody_normal
        interbody_relative_velocity = rigid_velocity + np.cross(omega, interbody_offset) - face_velocity
        direct = np.r_[_frame_components(frames[0], environment_relative_velocity), _frame_components(frames[1], interbody_relative_velocity)]
        projected = matrix @ qdot + bias
        closure_error = float(np.linalg.norm(direct - projected))
        closure_errors.append(closure_error)
        if closure_error > jacobian_policy["maximum_velocity_closure_error_m_s"]:
            raise MultistepGeometryJacobianError("velocity closure differs")
        if any(frame["orthonormality_error"] > jacobian_policy["maximum_frame_orthonormality_error"] or abs(frame["frame_determinant"] - 1.0) > jacobian_policy["maximum_frame_determinant_error"] for frame in frames):
            raise MultistepGeometryJacobianError("contact frame differs")
        features[feature] = features.get(feature, 0) + 1
        record = {
            "node_id": belief["node_id"],
            "node_index": belief["node_index"],
            "parent_node_index": belief["parent_node_index"],
            "depth": belief["depth"],
            "action_path": belief["action_path"],
            "belief_state_receipt_id": belief["belief_state_receipt_id"],
            "fresh_observation_applied": belief["fresh_observation_applied"],
            "environment_geometry": {"contact_id": environment["contact_id"], "plane_offset_m": plane_offset, "signed_gap_m": environment_gap},
            "interbody_geometry": {"contact_id": inter["contact_id"], "closest_feature": feature, "closest_point_m": witness, "barycentric_coordinates": list(barycentric), "normal": interbody_normal.tolist(), "signed_gap_m": interbody_gap},
            "contact_frames": frames,
            "relative_velocity_jacobian": matrix.tolist(),
            "affine_velocity_bias_m_s": bias.tolist(),
            "jacobian_shape": list(matrix.shape),
            "jacobian_rank": rank,
            "velocity_closure_error_m_s": closure_error,
            "geometry_regenerated_from_node_belief": True,
            "jacobian_relinearized_from_node_geometry": True,
        }
        record["geometry_jacobian_receipt_id"] = hashlib.sha256(canonical(record)).hexdigest()
        records.append(record)
    if features != {"face": 13, "edge_01": 27}:
        raise MultistepGeometryJacobianError("closest-feature transition differs")
    gap_by_index = {record["node_index"]: record["interbody_geometry"]["signed_gap_m"] for record in records}
    correction_effect = abs(gap_by_index[7] - gap_by_index[8])
    if correction_effect <= 1e-7:
        raise MultistepGeometryJacobianError("fresh observation geometry effect differs")
    result = {
        "schema": "worldmodel.multistep-geometry-jacobian-relinearization.v1",
        "status": "all_belief_node_geometry_and_jacobians_relinearized",
        "gate_2_evidence_identity": GATE2_IDENTITY,
        "multistep_belief_reconciliation_receipt_id": beliefs["multistep_belief_reconciliation_receipt_id"],
        "policy_id": policy["policy_id"],
        "node_records": records,
        "node_count": len(records),
        "contact_candidate_count": 2 * len(records),
        "closest_feature_counts": features,
        "minimum_interbody_signed_gap_m": min(record["interbody_geometry"]["signed_gap_m"] for record in records),
        "maximum_interbody_signed_gap_m": max(record["interbody_geometry"]["signed_gap_m"] for record in records),
        "maximum_absolute_environment_signed_gap_m": max(abs(record["environment_geometry"]["signed_gap_m"]) for record in records),
        "minimum_jacobian_rank": min(record["jacobian_rank"] for record in records),
        "maximum_velocity_closure_error_m_s": max(closure_errors),
        "fresh_observation_interbody_gap_effect_m": correction_effect,
        "geometry_regenerated_at_every_node": all(record["geometry_regenerated_from_node_belief"] for record in records),
        "jacobian_relinearized_at_every_node": all(record["jacobian_relinearized_from_node_geometry"] for record in records),
        "rollout_dynamics_executed": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    result["multistep_geometry_jacobian_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
