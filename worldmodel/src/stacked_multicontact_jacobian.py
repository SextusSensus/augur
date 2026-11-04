from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.multicontact_event_order_certificate import MulticontactEventOrderError, compile_multicontact_event_order
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle

GATE2 = (
    "worldmodel.round648.multicontact-event-order-certificate-evidence.v1",
    "2f464ce2277fa389ac59411e87f0d57e59d217fe3ced4ee360ff73def8468f9f",
    "7c74043e694cf1331b8a4c02b0cebf88cfa3a82c4efb9b946e9fed51d679c7e1",
)


class StackedMulticontactJacobianError(ValueError):
    pass


def _finite3(value: Any) -> bool:
    return isinstance(value,list) and len(value) == 3 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in value)


def _frame(normal: np.ndarray, tangent_reference: np.ndarray) -> np.ndarray:
    normal = normal/np.linalg.norm(normal)
    tangent = tangent_reference-normal*float(normal@tangent_reference)
    if np.linalg.norm(tangent) <= 1e-12:
        raise StackedMulticontactJacobianError("tangent reference differs")
    tangent = tangent/np.linalg.norm(tangent)
    tangent2 = np.cross(normal,tangent)
    tangent2 = tangent2/np.linalg.norm(tangent2)
    return np.vstack((normal,tangent,tangent2))


def compile_stacked_multicontact_jacobian(gate1_path: Path, gate2_path: Path, predecessor_path: Path, mesh_path: Path, scenario_path: Path, event_query_path: Path, query_path: Path) -> dict[str,Any]:
    evidence = json.loads(gate2_path.read_text(encoding="utf-8"))
    unsigned = dict(evidence)
    stored = unsigned.pop("evidence_identity",None)
    if evidence.get("schema") != GATE2[0] or evidence.get("status") != "pass" or stored != GATE2[1] or evidence.get("event_order_receipt_id") != GATE2[2] or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:
        raise StackedMulticontactJacobianError("Gate 2 evidence differs")
    try:
        event_receipt = compile_multicontact_event_order(gate1_path,predecessor_path,mesh_path,scenario_path,event_query_path)
    except (MulticontactEventOrderError,OSError,ValueError) as exc:
        raise StackedMulticontactJacobianError(str(exc)) from exc
    if event_receipt["event_order_receipt_id"] != GATE2[2]:
        raise StackedMulticontactJacobianError("Gate 2 event replay differs")

    query = json.loads(query_path.read_text(encoding="utf-8"))
    fields = {"schema","query_id","gate2_evidence_identity","gate2_receipt_id","evaluation_mode","nodal_velocity_m_s","environment_plane_tangent_reference","frame_impulses_n_s","covariance_rotation","minimum_stacked_rank","authority"}
    environment_id = "environment:n3--moving-plane"
    self_id = "self:n0--n4-n5-n6"
    if not isinstance(query,dict) or set(query) != fields or query["schema"] != "worldmodel.stacked-multicontact-jacobian-query.v1" or query["query_id"] != "round648-tied-stacked-contact-jacobian" or query["gate2_evidence_identity"] != GATE2[1] or query["gate2_receipt_id"] != GATE2[2] or query["evaluation_mode"] != "exact_tie_probe" or query["environment_plane_tangent_reference"] != [1.,0.,0.] or set(query["frame_impulses_n_s"]) != {environment_id,self_id} or any(not _finite3(value) for value in query["frame_impulses_n_s"].values()) or query["covariance_rotation"] != [[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]] or query["minimum_stacked_rank"] != 6 or query["authority"] != AUTHORITY:
        raise StackedMulticontactJacobianError("stacked query differs")

    mesh = json.loads(mesh_path.read_text(encoding="utf-8"))
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    node_order = [node["node_id"] for node in mesh["nodes"]]
    velocities = query["nodal_velocity_m_s"]
    if set(velocities) != set(node_order) or any(not _finite3(value) for value in velocities.values()):
        raise StackedMulticontactJacobianError("velocity state differs")
    rotation = np.asarray(query["covariance_rotation"],dtype=float)
    if np.linalg.norm(rotation.T@rotation-np.eye(3),ord=np.inf) > 1e-15 or np.linalg.det(rotation) < 1-1e-15:
        raise StackedMulticontactJacobianError("covariance rotation differs")

    tie_time = event_receipt["tie_probe"]["event_times_s"][self_id]
    alpha = tie_time/scenario["duration_s"]
    positions = {node:(1-alpha)*np.asarray(scenario["start_position_m"][node],dtype=float)+alpha*np.asarray(scenario["end_position_m"][node],dtype=float) for node in node_order}
    face = scenario["self_contact"]["face_node_ids"]
    vertex = scenario["self_contact"]["vertex_node_id"]
    witness,barycentric,region = closest_point_triangle(positions[vertex].tolist(),*(positions[node].tolist() for node in face))
    separation = positions[vertex]-np.asarray(witness)
    distance = float(np.linalg.norm(separation))
    if region != "face" or abs(distance-scenario["contact_thickness_m"]) > 2e-14 or min(barycentric) <= 0:
        raise StackedMulticontactJacobianError("tied self-contact geometry differs")
    self_frame = _frame(separation,positions[face[1]]-positions[face[0]])
    environment_normal = np.asarray(scenario["environment_contact"]["plane_normal"],dtype=float)
    environment_frame = _frame(environment_normal,np.asarray(query["environment_plane_tangent_reference"],dtype=float))

    dof = 3*len(node_order)
    self_jacobian = np.zeros((3,dof))
    for row,direction in enumerate(self_frame):
        self_jacobian[row,3*node_order.index(vertex):3*node_order.index(vertex)+3] = direction
        for weight,node in zip(barycentric,face):
            self_jacobian[row,3*node_order.index(node):3*node_order.index(node)+3] = -weight*direction
    environment_jacobian = np.zeros((3,dof))
    environment_vertex = scenario["environment_contact"]["vertex_node_id"]
    environment_jacobian[:,3*node_order.index(environment_vertex):3*node_order.index(environment_vertex)+3] = environment_frame
    stacked = np.vstack((environment_jacobian,self_jacobian))
    singular_values = np.linalg.svd(stacked,compute_uv=False)
    rank = int(np.linalg.matrix_rank(stacked,tol=1e-12))
    if rank < query["minimum_stacked_rank"]:
        raise StackedMulticontactJacobianError("stacked rank differs")

    flat_velocity = np.asarray([value for node in node_order for value in velocities[node]],dtype=float)
    self_relative_world = np.asarray(velocities[vertex],dtype=float)-sum(weight*np.asarray(velocities[node],dtype=float) for weight,node in zip(barycentric,face))
    tie_end_gap = event_receipt["tie_probe"]["derived_environment_end_gap_m"]
    environment_end_offset = float(np.dot(environment_normal,positions[environment_vertex]))-tie_end_gap
    environment_start_offset = scenario["environment_contact"]["start_plane_offset_m"]
    plane_speed = (environment_end_offset-environment_start_offset)/scenario["duration_s"]
    plane_velocity = plane_speed*environment_normal
    environment_relative_world = np.asarray(velocities[environment_vertex],dtype=float)-plane_velocity
    components = np.concatenate((environment_frame@environment_relative_world,self_frame@self_relative_world))
    direct_components = np.concatenate((environment_jacobian@flat_velocity-environment_frame@plane_velocity,self_jacobian@flat_velocity))
    projection_error = float(np.max(np.abs(components-direct_components)))

    impulses = np.concatenate((np.asarray(query["frame_impulses_n_s"][environment_id],dtype=float),np.asarray(query["frame_impulses_n_s"][self_id],dtype=float)))
    generalized = stacked.T@impulses
    contact_power = float(impulses@components)
    nodal_power = float(generalized@flat_velocity)
    plane_reaction_world = -environment_frame.T@impulses[:3]
    plane_power = float(plane_reaction_world@plane_velocity)
    power_error = abs(contact_power-(nodal_power+plane_power))

    rotated_frames = [environment_frame@rotation.T,self_frame@rotation.T]
    rotated_jacobians = []
    for original,frame_rotated in ((environment_jacobian,rotated_frames[0]),(self_jacobian,rotated_frames[1])):
        rotated = np.zeros_like(original)
        for node_index in range(len(node_order)):
            block = original[:,3*node_index:3*node_index+3]
            rotated[:,3*node_index:3*node_index+3] = block@rotation.T
        rotated_jacobians.append(rotated)
    rotated_stacked = np.vstack(rotated_jacobians)
    rotated_velocity = np.concatenate([rotation@np.asarray(velocities[node],dtype=float) for node in node_order])
    rotated_plane_velocity = rotation@plane_velocity
    rotated_components = rotated_stacked@rotated_velocity
    rotated_components[:3] -= rotated_frames[0]@rotated_plane_velocity
    component_covariance_error = float(np.max(np.abs(rotated_components-components)))
    rotated_generalized = rotated_stacked.T@impulses
    expected_rotated_generalized = np.concatenate([rotation@generalized[3*index:3*index+3] for index in range(len(node_order))])
    generalized_covariance_error = float(np.max(np.abs(rotated_generalized-expected_rotated_generalized)))
    if projection_error > 1e-12 or power_error > 1e-12 or component_covariance_error > 1e-12 or generalized_covariance_error > 1e-12:
        raise StackedMulticontactJacobianError("kinematic certificate differs")

    frames = {environment_id:environment_frame.tolist(),self_id:self_frame.tolist()}
    receipt = {
        "schema":"worldmodel.stacked-multicontact-jacobian.v1","status":"stacked_frames_jacobians_rank_covariance_power_verified","gate2_evidence_identity":stored,"gate2_receipt_id":GATE2[2],"query_id":query["query_id"],"evaluation_mode":query["evaluation_mode"],"evaluation_time_s":tie_time,"node_order":node_order,"contact_order":[environment_id,self_id],
        "contact_frames":frames,"frame_orthogonality_max_error":max(float(np.max(np.abs(frame@frame.T-np.eye(3)))) for frame in (environment_frame,self_frame)),"frame_handedness_minimum":min(float(np.dot(np.cross(frame[1],frame[2]),frame[0])) for frame in (environment_frame,self_frame)),
        "self_contact_barycentric_coordinates":barycentric,"environment_plane_normal_speed_m_s":plane_speed,"environment_plane_velocity_m_s":plane_velocity.tolist(),
        "stacked_jacobian_shape":list(stacked.shape),"stacked_contact_jacobian":stacked.tolist(),"stacked_jacobian_rank":rank,"stacked_jacobian_singular_values":singular_values.tolist(),"stacked_jacobian_nonzero_count":int(np.count_nonzero(stacked)),
        "relative_velocity_frame_m_s":components.tolist(),"direct_projection_max_error_m_s":projection_error,"frame_impulses_n_s":query["frame_impulses_n_s"],"generalized_nodal_impulse_n_s":{node:generalized[3*index:3*index+3].tolist() for index,node in enumerate(node_order)},"environment_plane_reaction_world_n_s":plane_reaction_world.tolist(),"contact_relative_power_w":contact_power,"nodal_power_w":nodal_power,"environment_plane_power_w":plane_power,"power_duality_error_w":power_error,
        "rotation_covariance_component_error_m_s":component_covariance_error,"rotation_covariance_generalized_impulse_error_n_s":generalized_covariance_error,
        "repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["stacked_jacobian_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt
