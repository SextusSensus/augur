from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.stacked_multicontact_jacobian import StackedMulticontactJacobianError, compile_stacked_multicontact_jacobian

GATE3 = (
    "worldmodel.round648.stacked-multicontact-jacobian-evidence.v1",
    "ae85e0dbea4d89ffc94739ac407fabc6dac00a6625a45b1fd45c31b10fdc64c4",
    "7c4dd2798f2d46cbc3dbae92804fbaad30944623b680bce156959c52e701524d",
)


class CoupledMulticontactDelassusError(ValueError):
    pass


def _tetra_volume(points: list[np.ndarray]) -> float:
    return abs(float(np.linalg.det(np.column_stack((points[1]-points[0],points[2]-points[0],points[3]-points[0])))))/6.0


def compile_coupled_multicontact_delassus(gate1_path: Path, gate2_path: Path, gate3_path: Path, predecessor_path: Path, mesh_path: Path, scenario_path: Path, event_query_path: Path, jacobian_query_path: Path, query_path: Path) -> dict[str,Any]:
    evidence = json.loads(gate3_path.read_text(encoding="utf-8"))
    unsigned = dict(evidence)
    stored = unsigned.pop("evidence_identity",None)
    if evidence.get("schema") != GATE3[0] or evidence.get("status") != "pass" or stored != GATE3[1] or evidence.get("stacked_jacobian_receipt_id") != GATE3[2] or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:
        raise CoupledMulticontactDelassusError("Gate 3 evidence differs")
    try:
        kinematics = compile_stacked_multicontact_jacobian(gate1_path,gate2_path,predecessor_path,mesh_path,scenario_path,event_query_path,jacobian_query_path)
    except (StackedMulticontactJacobianError,OSError,ValueError) as exc:
        raise CoupledMulticontactDelassusError(str(exc)) from exc
    if kinematics["stacked_jacobian_receipt_id"] != GATE3[2]:
        raise CoupledMulticontactDelassusError("Gate 3 replay differs")

    query = json.loads(query_path.read_text(encoding="utf-8"))
    fields = {"schema","query_id","gate3_evidence_identity","gate3_receipt_id","effective_metric_model","implicit_step_s","edge_stiffness_n_m","probe_contact_impulse_n_s","minimum_off_diagonal_frobenius_kg_inverse","maximum_symmetry_error_kg_inverse","minimum_eigenvalue_kg_inverse","authority"}
    impulse = query.get("probe_contact_impulse_n_s") if isinstance(query,dict) else None
    if set(query) != fields or query["schema"] != "worldmodel.coupled-multicontact-delassus-query.v1" or query["query_id"] != "round648-consistent-mass-coupled-delassus" or query["gate3_evidence_identity"] != GATE3[1] or query["gate3_receipt_id"] != GATE3[2] or query["effective_metric_model"] != "consistent_mass_plus_graph_elastic_tangent" or query["implicit_step_s"] != .01 or query["edge_stiffness_n_m"] != 1e6 or not isinstance(impulse,list) or len(impulse) != 6 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in impulse) or query["minimum_off_diagonal_frobenius_kg_inverse"] != 1e-6 or query["maximum_symmetry_error_kg_inverse"] != 1e-12 or query["minimum_eigenvalue_kg_inverse"] != 1e-12 or query["authority"] != AUTHORITY:
        raise CoupledMulticontactDelassusError("Delassus query differs")

    mesh = json.loads(mesh_path.read_text(encoding="utf-8"))
    node_order = kinematics["node_order"]
    if [node["node_id"] for node in mesh["nodes"]] != node_order or len(mesh.get("material_regions",[])) != 1:
        raise CoupledMulticontactDelassusError("mesh contract differs")
    density = float(mesh["material_regions"][0]["density_kg_m3"])
    references = {node["node_id"]:np.asarray(node["reference_position_m"],dtype=float) for node in mesh["nodes"]}
    scalar_mass = np.zeros((len(node_order),len(node_order)))
    total_volume = 0.0
    for element in mesh["elements"]:
        ids = element["node_ids"]
        volume = _tetra_volume([references[node] for node in ids])
        if volume <= 0 or not math.isfinite(volume):
            raise CoupledMulticontactDelassusError("nonpositive reference element")
        total_volume += volume
        local = density*volume/20.0*(np.ones((4,4))+np.eye(4))
        for a,node_a in enumerate(ids):
            for b,node_b in enumerate(ids):
                scalar_mass[node_order.index(node_a),node_order.index(node_b)] += local[a,b]
    mass = np.kron(scalar_mass,np.eye(3))
    eigen_mass = np.linalg.eigvalsh(mass)
    if eigen_mass[0] <= 0:
        raise CoupledMulticontactDelassusError("consistent mass is not positive definite")
    graph_laplacian = np.zeros_like(scalar_mass)
    edges: set[tuple[int,int]] = set()
    for element in mesh["elements"]:
        indices = [node_order.index(node) for node in element["node_ids"]]
        for a in range(4):
            for b in range(a+1,4):
                edges.add(tuple(sorted((indices[a],indices[b]))))
    for a,b in edges:
        graph_laplacian[a,a] += 1.0
        graph_laplacian[b,b] += 1.0
        graph_laplacian[a,b] -= 1.0
        graph_laplacian[b,a] -= 1.0
    stiffness = query["edge_stiffness_n_m"]*np.kron(graph_laplacian,np.eye(3))
    effective_metric = mass+query["implicit_step_s"]**2*stiffness
    effective_eigenvalues = np.linalg.eigvalsh(effective_metric)
    jacobian = np.asarray(kinematics["stacked_contact_jacobian"],dtype=float)
    solved = np.linalg.solve(effective_metric,jacobian.T)
    delassus = jacobian@solved
    symmetry_error = float(np.max(np.abs(delassus-delassus.T)))
    eigenvalues = np.linalg.eigvalsh(delassus)
    off_diagonal = delassus[:3,3:]
    off_norm = float(np.linalg.norm(off_diagonal,ord="fro"))
    if symmetry_error > query["maximum_symmetry_error_kg_inverse"] or eigenvalues[0] < query["minimum_eigenvalue_kg_inverse"] or off_norm < query["minimum_off_diagonal_frobenius_kg_inverse"]:
        raise CoupledMulticontactDelassusError("coupled operator certificate differs")
    block_diagonal = delassus.copy()
    block_diagonal[:3,3:] = 0.0
    block_diagonal[3:,:3] = 0.0
    probe = np.asarray(impulse,dtype=float)
    coupled_response = delassus@probe
    uncoupled_response = block_diagonal@probe
    response_delta = coupled_response-uncoupled_response
    response_delta_norm = float(np.linalg.norm(response_delta))
    if response_delta_norm <= 1e-9:
        raise CoupledMulticontactDelassusError("off-diagonal response is inactive")
    generalized = jacobian.T@probe
    kinetic_dual = float(generalized@np.linalg.solve(effective_metric,generalized))
    contact_dual = float(probe@delassus@probe)
    duality_error = abs(kinetic_dual-contact_dual)
    if duality_error > 1e-12:
        raise CoupledMulticontactDelassusError("mass/contact duality differs")

    receipt = {
        "schema":"worldmodel.coupled-multicontact-delassus.v1","status":"coupled_delassus_off_diagonal_interaction_verified","gate3_evidence_identity":stored,"gate3_receipt_id":GATE3[2],"query_id":query["query_id"],"effective_metric_model":query["effective_metric_model"],"implicit_step_s":query["implicit_step_s"],"edge_stiffness_n_m":query["edge_stiffness_n_m"],"node_order":node_order,
        "consistent_mass_shape":list(mass.shape),"consistent_mass_partition_sum_kg":float(np.sum(scalar_mass)),"physical_body_mass_kg":density*total_volume,"consistent_mass_minimum_eigenvalue_kg":float(eigen_mass[0]),"elastic_graph_edge_count":len(edges),"effective_metric_minimum_eigenvalue_kg":float(effective_eigenvalues[0]),
        "delassus_shape":list(delassus.shape),"delassus_operator_kg_inverse":delassus.tolist(),"delassus_symmetry_max_error_kg_inverse":symmetry_error,"delassus_eigenvalues_kg_inverse":eigenvalues.tolist(),"off_diagonal_block_kg_inverse":off_diagonal.tolist(),"off_diagonal_frobenius_kg_inverse":off_norm,"reciprocity_max_error_kg_inverse":float(np.max(np.abs(off_diagonal-delassus[3:,:3].T))),
        "probe_contact_impulse_n_s":impulse,"coupled_contact_velocity_change_m_s":coupled_response.tolist(),"block_diagonal_contact_velocity_change_m_s":uncoupled_response.tolist(),"off_diagonal_response_delta_m_s":response_delta.tolist(),"off_diagonal_response_delta_norm_m_s":response_delta_norm,"mass_contact_duality_error_j":duality_error,
        "repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["coupled_delassus_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt
