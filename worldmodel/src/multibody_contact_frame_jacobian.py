from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.multibody_continuous_event_order import compile_multibody_continuous_event_order
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

GATE3 = "9744ccbb55a13d5704a5471fc6891f674a2ec02b8615b4353259c5c8dcfd3a9f"


class MultibodyContactJacobianError(ValueError): pass


def _evidence(path: Path) -> dict[str, Any]:
    value=json.loads(path.read_text(encoding="utf-8"));unsigned=dict(value);stored=unsigned.pop("evidence_identity",None)
    if value.get("schema")!="worldmodel.round649.multibody-continuous-event-order-evidence.v1" or value.get("round")!=649 or value.get("gate")!=3 or value.get("status")!="pass" or stored!=GATE3 or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False: raise MultibodyContactJacobianError("Gate 3 evidence differs")
    return value


def _frame(normal: np.ndarray, anchor: np.ndarray) -> np.ndarray:
    normal=normal/np.linalg.norm(normal);reference=anchor-normal*float(anchor@normal)
    if np.linalg.norm(reference)<=1e-12: raise MultibodyContactJacobianError("frame anchor differs")
    reference/=np.linalg.norm(reference);t1=np.cross(reference,normal);t1/=np.linalg.norm(t1);t2=np.cross(normal,t1);frame=np.vstack((normal,t1,t2))
    if np.linalg.det(frame)<1-1e-12: raise MultibodyContactJacobianError("contact frame differs")
    return frame


def _operator(nodes: dict[str,np.ndarray], center: np.ndarray, face_ids: list[str], bary: np.ndarray, radius: float, plane_normal: np.ndarray, plane_velocity: np.ndarray) -> tuple[np.ndarray,np.ndarray,list[dict[str,Any]]]:
    order=sorted(nodes);index={node:i for i,node in enumerate(order)};J=np.zeros((6,27));bias=np.zeros(6);frames=[]
    face_point=sum(bary[i]*nodes[node] for i,node in enumerate(face_ids));normal=(center-face_point);normal/=np.linalg.norm(normal)
    face_anchor=nodes[face_ids[1]]-nodes[face_ids[0]]
    for contact_index,(contact_id,n,anchor,weights,contact_nodes,pv) in enumerate((("environment:sphere--moving-ceiling",plane_normal,normal,np.zeros(0),[],plane_velocity),("interbody:sphere--chain-face",normal,face_anchor,bary,face_ids,np.zeros(3)))):
        frame=_frame(n,anchor);r=-radius*n;rows=slice(3*contact_index,3*contact_index+3)
        for component,axis in enumerate(frame):
            row=3*contact_index+component
            for weight,node in zip(weights,contact_nodes): J[row,3*index[node]:3*index[node]+3]=-weight*axis
            J[row,21:24]=axis;J[row,24:27]=np.cross(r,axis);bias[row]=-float(axis@pv)
        frames.append({"contact_id":contact_id,"normal":frame[0].tolist(),"tangent_1":frame[1].tolist(),"tangent_2":frame[2].tolist(),"rigid_contact_offset_m":r.tolist(),"frame_determinant":float(np.linalg.det(frame))})
    return J,bias,frames


def compile_multibody_contact_jacobian(gate3_path:Path,gate2_path:Path,gate1_path:Path,predecessor_path:Path,mesh_path:Path,scene_path:Path,candidate_query_path:Path,event_query_path:Path,jacobian_query_path:Path)->dict[str,Any]:
    evidence=_evidence(gate3_path);events=compile_multibody_continuous_event_order(gate2_path,gate1_path,predecessor_path,mesh_path,scene_path,candidate_query_path,event_query_path)
    if events["continuous_event_order_receipt_id"]!=evidence["continuous_event_order_receipt_id"]: raise MultibodyContactJacobianError("Gate 3 receipt differs")
    query=json.loads(jacobian_query_path.read_text(encoding="utf-8"));expected={"schema":"worldmodel.multibody-contact-jacobian-query.v1","query_id":"round649-exact-tie-stacked-body-jacobian","gate_3_evidence_identity":GATE3,"evaluation_time_source":"gate3_tie_control_target_event_time_s","deformable_velocity_source":"zero_reference_velocity","rigid_twist_source":"scene_start_twist","frame_policy":"normal_then_geometry_anchor_right_handed","generalized_velocity_order":["deformable_node_velocity_lexicographic_21","rigid_linear_velocity_3","rigid_angular_velocity_3"],"contact_order":["environment:sphere--moving-ceiling","interbody:sphere--chain-face"],"probe_contact_impulse_n_s":[3.0,-0.4,0.7,5.0,1.2,-0.8],"covariance_rotation":[[.36,-.48,.8],[.8,.6,0.],[-.48,.64,.6]],"maximum_kinematic_error_m_s":1e-12,"maximum_power_error_w":1e-12,"maximum_covariance_error":1e-12,"authority":AUTHORITY}
    if query!=expected: raise MultibodyContactJacobianError("Jacobian query differs")
    scene=json.loads(scene_path.read_text(encoding="utf-8"));mesh=json.loads(mesh_path.read_text(encoding="utf-8"));nodes={node["node_id"]:np.array(node["current_position_m"],float) for node in mesh["nodes"]};rigid=scene["bodies"][1];alpha=events["tie_control"]["target_event_time_s"]/scene["duration_s"];center=(1-alpha)*np.array(rigid["start_center_m"])+alpha*np.array(rigid["end_center_m"]);face_ids=scene["contacts"][0]["face_node_ids"];bary=np.array([1/3,1/3,1/3],float)
    plane_normal=np.array(scene["environment"]["normal"],float);tie_end=events["tie_control"]["derived_environment_end_offset_m"];plane_speed=(tie_end-scene["environment"]["start_offset_m"])/scene["duration_s"];plane_velocity=plane_speed*plane_normal
    J,bias,frames=_operator(nodes,center,face_ids,bary,rigid["radius_m"],plane_normal,plane_velocity);qdot=np.zeros(27);qdot[21:24]=rigid["start_linear_velocity_m_s"];qdot[24:27]=rigid["start_angular_velocity_rad_s"]
    matrix_velocity=J@qdot+bias;direct=[]
    for item in frames:
        F=np.vstack((item["normal"],item["tangent_1"],item["tangent_2"]));r=np.array(item["rigid_contact_offset_m"]);sphere_velocity=qdot[21:24]+np.cross(qdot[24:27],r);other=plane_velocity if item["contact_id"].startswith("environment") else np.zeros(3);direct.extend((F@(sphere_velocity-other)).tolist())
    direct=np.array(direct);kinematic_error=float(np.max(np.abs(matrix_velocity-direct)))
    impulse=np.array(query["probe_contact_impulse_n_s"]);generalized=J.T@impulse;relative_power=float(impulse@matrix_velocity);body_power=float(qdot@generalized);bias_power=float(impulse@bias);power_error=abs(relative_power-(body_power+bias_power))
    R=np.array(query["covariance_rotation"]);orthogonality=float(np.max(np.abs(R.T@R-np.eye(3))));det_error=abs(float(np.linalg.det(R))-1)
    rotated_nodes={k:R@v for k,v in nodes.items()};Jr,biasr,framesr=_operator(rotated_nodes,R@center,face_ids,bary,rigid["radius_m"],R@plane_normal,R@plane_velocity);qdotr=np.zeros(27)
    for i in range(7): qdotr[3*i:3*i+3]=R@qdot[3*i:3*i+3]
    qdotr[21:24]=R@qdot[21:24];qdotr[24:27]=R@qdot[24:27];rotated_velocity=Jr@qdotr+biasr;component_covariance=float(np.max(np.abs(rotated_velocity-matrix_velocity)));gr=Jr.T@impulse
    expected_gr=np.zeros(27)
    for i in range(9): expected_gr[3*i:3*i+3]=R@generalized[3*i:3*i+3]
    impulse_covariance=float(np.max(np.abs(gr-expected_gr)))
    rank=int(np.linalg.matrix_rank(J,tol=1e-12));nonzeros=int(np.count_nonzero(np.abs(J)>1e-15))
    if rank!=6 or kinematic_error>query["maximum_kinematic_error_m_s"] or power_error>query["maximum_power_error_w"] or max(orthogonality,det_error,component_covariance,impulse_covariance)>query["maximum_covariance_error"]:
        raise MultibodyContactJacobianError(f"Jacobian certificate differs: rank={rank}, kinematics={kinematic_error}, power={power_error}, rotation=({orthogonality},{det_error},{component_covariance},{impulse_covariance})")
    receipt={"schema":"worldmodel.multibody-contact-frame-jacobian.v1","status":"stacked_multibody_contact_kinematics_verified","gate_3_evidence_identity":GATE3,"continuous_event_order_receipt_id":events["continuous_event_order_receipt_id"],"query_id":query["query_id"],"evaluation_time_s":events["tie_control"]["target_event_time_s"],"generalized_velocity_dimension":27,"stacked_jacobian_shape":[6,27],"stacked_jacobian_rank":rank,"stacked_jacobian_nonzero_count":nonzeros,"contact_frames":frames,"stacked_jacobian":J.tolist(),"affine_environment_velocity_bias_m_s":bias.tolist(),"matrix_contact_velocity_m_s":matrix_velocity.tolist(),"direct_contact_velocity_m_s":direct.tolist(),"maximum_kinematic_error_m_s":kinematic_error,"probe_contact_impulse_n_s":impulse.tolist(),"generalized_impulse":generalized.tolist(),"relative_contact_power_w":relative_power,"body_power_w":body_power,"environment_bias_power_w":bias_power,"power_duality_error_w":power_error,"rotation_orthogonality_error":orthogonality,"rotation_determinant_error":det_error,"rotation_component_covariance_error_m_s":component_covariance,"rotation_generalized_impulse_covariance_error":impulse_covariance,"contact_response_solved":False,"simulation_step_computed":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["multibody_contact_jacobian_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
