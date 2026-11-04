from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.fresh_multibody_coupled_operator import _assemble
from src.multistep_belief_reconciliation import compile_multistep_belief_reconciliation
from src.multistep_geometry_jacobian_relinearization import compile_multistep_geometry_jacobian
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

GATE3_IDENTITY = "6456b8f8dff9bb721305ebe761bb53c300ac1e44e6f274c71fafcc12a584b7c4"
GATE3_RECEIPT = "bb7ebe8400fb608c8febef03742cd0031bff3f3668dda8f335994d2e0e980cdf"


class MultistepCoupledOperatorError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MultistepCoupledOperatorError("JSON root must be an object")
    return value


def _verified_gate3(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round652.multistep-geometry-jacobian-evidence.v1"
        or value.get("round") != 652
        or value.get("gate") != 3
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE3_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("multistep_geometry_jacobian_receipt_id") != GATE3_RECEIPT
        or value.get("physical_execution_authorized") is not False
    ):
        raise MultistepCoupledOperatorError("Gate 3 evidence differs")
    return value


def compile_multistep_coupled_operators(
    seal_path: Path,
    gate1_evidence_path: Path,
    gate2_evidence_path: Path,
    gate3_evidence_path: Path,
    rollout_contract_path: Path,
    belief_input_path: Path,
    geometry_policy_path: Path,
    operator_policy_path: Path,
    mesh_path: Path,
    scene_path: Path,
) -> dict[str, Any]:
    gate3 = _verified_gate3(gate3_evidence_path)
    beliefs = compile_multistep_belief_reconciliation(seal_path, gate1_evidence_path, rollout_contract_path, belief_input_path)
    geometry = compile_multistep_geometry_jacobian(seal_path, gate1_evidence_path, gate2_evidence_path, rollout_contract_path, belief_input_path, geometry_policy_path)
    if geometry["multistep_geometry_jacobian_receipt_id"] != gate3["multistep_geometry_jacobian_receipt_id"]:
        raise MultistepCoupledOperatorError("Gate 3 replay differs")
    policy = _load(operator_policy_path)
    expected = {
        "schema": "worldmodel.multistep-coupled-operator-policy.v1",
        "policy_id": "round652-mass-compliance-delassus-at-all-belief-nodes",
        "gate_3_evidence_identity": GATE3_IDENTITY,
        "effective_step_s": 0.001,
        "deformable_edge_stiffness_n_m": 2000.0,
        "mass_model": "declared_lumped_nodal_plus_world_rigid_spatial",
        "compliance_model": "inverse_fresh_effective_metric",
        "probe_contact_impulse_n_s": [2.0, -0.3, 0.4, 4.0, 0.8, -0.6],
        "minimum_effective_metric_eigenvalue": 0.001,
        "minimum_delassus_eigenvalue_kg_inverse": 0.001,
        "minimum_cross_contact_block_frobenius_kg_inverse": 1.0,
        "minimum_fresh_observation_delassus_effect": 1e-10,
        "maximum_symmetry_error": 1e-12,
        "maximum_inverse_closure_error": 1e-10,
        "maximum_duality_error_j": 1e-10,
        "modalities": {"image_input": False, "image_output": False, "video_input": False, "video_output": False},
        "authority": AUTHORITY,
    }
    if policy != expected:
        raise MultistepCoupledOperatorError("operator policy differs")
    mesh = _load(mesh_path)
    scene = _load(scene_path)
    masses = {node["node_id"]: float(node["mass_kg"]) for node in mesh["nodes"]}
    rigid = next((body for body in scene["bodies"] if body["body_id"] == "rigid:sphere"), None)
    if rigid is None:
        raise MultistepCoupledOperatorError("rigid body differs")
    inertia = np.array(rigid["body_inertia_kg_m2"], dtype=float)
    impulse = np.array(policy["probe_contact_impulse_n_s"], dtype=float)
    geometry_by_index = {record["node_index"]: record for record in geometry["node_records"]}
    records: list[dict[str, Any]] = []
    delassus_by_index: dict[int, np.ndarray] = {}
    for belief in beliefs["belief_records"]:
        index = belief["node_index"]
        state = belief["complete_belief_state"]
        nodes = {node: np.array(value, dtype=float) for node, value in state["deformable_position_m"].items()}
        mass, metric, edge_count, edge_lengths = _assemble(nodes, masses, mesh["elements"], float(rigid["mass_kg"]), inertia, policy["effective_step_s"], policy["deformable_edge_stiffness_n_m"])
        compliance = np.linalg.inv(metric)
        jacobian = np.array(geometry_by_index[index]["relative_velocity_jacobian"], dtype=float)
        delassus = jacobian @ compliance @ jacobian.T
        metric_eigenvalues = np.linalg.eigvalsh(metric)
        delassus_eigenvalues = np.linalg.eigvalsh(delassus)
        symmetry = max(float(np.max(np.abs(metric - metric.T))), float(np.max(np.abs(compliance - compliance.T))), float(np.max(np.abs(delassus - delassus.T))))
        inverse_error = float(np.max(np.abs(metric @ compliance - np.eye(27))))
        generalized_impulse = jacobian.T @ impulse
        contact_quadratic = float(impulse @ delassus @ impulse)
        generalized_quadratic = float(generalized_impulse @ compliance @ generalized_impulse)
        duality_error = abs(contact_quadratic - generalized_quadratic)
        cross = float(np.linalg.norm(delassus[:3, 3:]))
        block = delassus.copy()
        block[:3, 3:] = 0.0
        block[3:, :3] = 0.0
        coupling_response = float(np.linalg.norm(delassus @ impulse - block @ impulse))
        if metric_eigenvalues[0] < policy["minimum_effective_metric_eigenvalue"] or delassus_eigenvalues[0] < policy["minimum_delassus_eigenvalue_kg_inverse"] or cross < policy["minimum_cross_contact_block_frobenius_kg_inverse"] or symmetry > policy["maximum_symmetry_error"] or inverse_error > policy["maximum_inverse_closure_error"] or duality_error > policy["maximum_duality_error_j"]:
            raise MultistepCoupledOperatorError("operator certificate differs")
        record = {
            "node_id": belief["node_id"],
            "node_index": index,
            "depth": belief["depth"],
            "action_path": belief["action_path"],
            "belief_state_receipt_id": belief["belief_state_receipt_id"],
            "geometry_jacobian_receipt_id": geometry_by_index[index]["geometry_jacobian_receipt_id"],
            "deformable_edge_count": edge_count,
            "edge_length_range_m": [min(edge_lengths), max(edge_lengths)],
            "mass_matrix_kg": mass.tolist(),
            "effective_metric": metric.tolist(),
            "compliance_operator": compliance.tolist(),
            "delassus_operator_kg_inverse": delassus.tolist(),
            "minimum_effective_metric_eigenvalue": float(metric_eigenvalues[0]),
            "minimum_delassus_eigenvalue_kg_inverse": float(delassus_eigenvalues[0]),
            "maximum_symmetry_error": symmetry,
            "inverse_closure_error": inverse_error,
            "cross_contact_block_frobenius_kg_inverse": cross,
            "coupling_response_delta_norm_m_s": coupling_response,
            "contact_quadratic_j": contact_quadratic,
            "generalized_compliance_quadratic_j": generalized_quadratic,
            "duality_error_j": duality_error,
            "operator_reconstructed_from_node_belief_and_jacobian": True,
        }
        record["coupled_operator_receipt_id"] = hashlib.sha256(canonical(record)).hexdigest()
        records.append(record)
        delassus_by_index[index] = delassus
    fresh_effect = float(np.linalg.norm(delassus_by_index[7] - delassus_by_index[8]))
    if fresh_effect < policy["minimum_fresh_observation_delassus_effect"]:
        raise MultistepCoupledOperatorError("fresh observation operator effect differs")
    result = {
        "schema": "worldmodel.multistep-coupled-operator-reconstruction.v1",
        "status": "all_belief_node_coupled_operators_reconstructed",
        "gate_3_evidence_identity": GATE3_IDENTITY,
        "multistep_geometry_jacobian_receipt_id": geometry["multistep_geometry_jacobian_receipt_id"],
        "policy_id": policy["policy_id"],
        "node_records": records,
        "node_count": len(records),
        "minimum_effective_metric_eigenvalue": min(record["minimum_effective_metric_eigenvalue"] for record in records),
        "minimum_delassus_eigenvalue_kg_inverse": min(record["minimum_delassus_eigenvalue_kg_inverse"] for record in records),
        "minimum_cross_contact_block_frobenius_kg_inverse": min(record["cross_contact_block_frobenius_kg_inverse"] for record in records),
        "maximum_symmetry_error": max(record["maximum_symmetry_error"] for record in records),
        "maximum_inverse_closure_error": max(record["inverse_closure_error"] for record in records),
        "maximum_duality_error_j": max(record["duality_error_j"] for record in records),
        "fresh_observation_delassus_effect_frobenius_kg_inverse": fresh_effect,
        "operators_reconstructed_at_every_node": all(record["operator_reconstructed_from_node_belief_and_jacobian"] for record in records),
        "contact_response_solved": False,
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
    result["multistep_coupled_operator_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
