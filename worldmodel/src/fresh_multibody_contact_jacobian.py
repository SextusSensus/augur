from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.fresh_multibody_contact_geometry import compile_fresh_contact_geometry
from src.fresh_multibody_state_reconciliation import compile_fresh_multibody_state
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

GATE2="2c1d1af2fe2daa8c290fbd2c413619453038e030efa3507c565d72f19f06631a"
class FreshContactJacobianError(ValueError):pass
def _verified(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text());u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round651.fresh-multibody-contact-geometry-evidence.v1" or v.get("round")!=651 or v.get("gate")!=2 or v.get("status")!="pass" or stored!=GATE2 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise FreshContactJacobianError("Gate 2 evidence differs")
 return v
def _frame(normal:np.ndarray,anchor:np.ndarray)->np.ndarray:
 n=normal/np.linalg.norm(normal);a=anchor-n*float(anchor@n)
 if np.linalg.norm(a)<=1e-12:raise FreshContactJacobianError("contact frame anchor is degenerate")
 t1=np.cross(a/np.linalg.norm(a),n);t1/=np.linalg.norm(t1);t2=np.cross(n,t1);F=np.vstack((n,t1,t2))
 if abs(float(np.linalg.det(F))-1)>1e-12 or np.max(np.abs(F@F.T-np.eye(3)))>1e-12:raise FreshContactJacobianError("contact frame is not right-handed orthonormal")
 return F
def _operator(nodes:dict[str,np.ndarray],center:np.ndarray,face_ids:list[str],bary:np.ndarray,radius:float,plane_normal:np.ndarray,plane_velocity:np.ndarray)->tuple[np.ndarray,np.ndarray,list[dict[str,Any]]]:
 order=sorted(nodes);index={x:i for i,x in enumerate(order)};face=sum(float(bary[i])*nodes[x] for i,x in enumerate(face_ids));inter_n=center-face;inter_n/=np.linalg.norm(inter_n);edge=nodes[face_ids[1]]-nodes[face_ids[0]];J=np.zeros((6,27));bias=np.zeros(6);frames=[]
 for ci,(cid,n,anchor,weights,cids,other_velocity) in enumerate((("environment:sphere--moving-ceiling",plane_normal,inter_n,[],[],plane_velocity),("interbody:sphere--chain-face",inter_n,edge,bary,face_ids,np.zeros(3)))):
  F=_frame(n,anchor);r=-radius*n
  for component,axis in enumerate(F):
   row=3*ci+component
   for weight,node in zip(weights,cids):J[row,3*index[node]:3*index[node]+3]=-float(weight)*axis
   J[row,21:24]=axis;J[row,24:27]=np.cross(r,axis);bias[row]=-float(axis@other_velocity)
  frames.append({"contact_id":cid,"normal":F[0].tolist(),"tangent_1":F[1].tolist(),"tangent_2":F[2].tolist(),"rigid_contact_offset_m":r.tolist(),"frame_determinant":float(np.linalg.det(F)),"orthonormality_error":float(np.max(np.abs(F@F.T-np.eye(3))))})
 return J,bias,frames
def compile_fresh_contact_jacobian(gate2_fresh_path:Path,gate1_fresh_path:Path,seal_path:Path,gate3_path:Path,gate2_path:Path,gate1_action_path:Path,request_path:Path,examples_root:Path,evidence_root:Path,action_path:Path,event_query_path:Path,transition_query_path:Path,reconciliation_query_path:Path,geometry_query_path:Path,jacobian_query_path:Path)->dict[str,Any]:
 ev=_verified(gate2_fresh_path);geometry=compile_fresh_contact_geometry(gate1_fresh_path,seal_path,gate3_path,gate2_path,gate1_action_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path,geometry_query_path)
 if geometry["fresh_contact_geometry_receipt_id"]!=ev["fresh_contact_geometry_receipt_id"]:raise FreshContactJacobianError("Gate 2 receipt differs")
 state=compile_fresh_multibody_state(seal_path,gate3_path,gate2_path,gate1_action_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path)["complete_state"]
 q=json.loads(jacobian_query_path.read_text());expected={"schema":"worldmodel.fresh-multibody-contact-jacobian-query.v1","query_id":"round651-sequence-41-fresh-contact-jacobian","gate_2_evidence_identity":GATE2,"frame_policy":"normal_then_rotating_geometry_anchor_right_handed","generalized_velocity_order":["deformable_node_velocity_lexicographic_21","rigid_linear_velocity_3","rigid_angular_velocity_3"],"contact_order":["environment:sphere--moving-ceiling","interbody:sphere--chain-face"],"probe_contact_impulse_n_s":[3.,-.4,.7,5.,1.2,-.8],"covariance_rotation":[[.36,-.48,.8],[.8,.6,0.],[-.48,.64,.6]],"expected_stacked_rank":6,"maximum_frame_error":1e-12,"maximum_kinematic_error_m_s":1e-12,"maximum_normal_velocity_error_m_s":1e-12,"maximum_power_error_w":1e-12,"maximum_covariance_error":1e-12,"authority":AUTHORITY}
 if q!=expected:raise FreshContactJacobianError("Jacobian query differs")
 nodes={x:np.array(v,float) for x,v in state["deformable_position_m"].items()};velocities={x:np.array(v,float) for x,v in state["deformable_velocity_m_s"].items()};center=np.array(state["rigid_center_m"],float);linear=np.array(state["rigid_linear_velocity_m_s"],float);angular=np.array(state["rigid_angular_velocity_rad_s"],float);inter=geometry["interbody_candidate"];env=geometry["environment_candidate"];ids=inter["face_node_ids"];bary=np.array(inter["barycentric_coordinates"],float);plane_n=np.array(env["plane_normal"],float);plane_velocity=env["plane_offset_velocity_m_s"]*plane_n
 J,bias,frames=_operator(nodes,center,ids,bary,.1,plane_n,plane_velocity);qdot=np.concatenate([velocities[x] for x in sorted(nodes)]+[linear,angular]);matrix=J@qdot+bias;direct=[]
 for f in frames:
  F=np.vstack((f["normal"],f["tangent_1"],f["tangent_2"]));r=np.array(f["rigid_contact_offset_m"]);other=plane_velocity if f["contact_id"].startswith("environment") else sum(float(bary[i])*velocities[x] for i,x in enumerate(ids));direct.extend((F@(linear+np.cross(angular,r)-other)).tolist())
 direct=np.array(direct);kinematic=float(np.max(np.abs(matrix-direct)));normal_error=max(abs(matrix[0]-env["relative_normal_velocity_m_s"]),abs(matrix[3]-inter["relative_normal_velocity_m_s"]));impulse=np.array(q["probe_contact_impulse_n_s"]);generalized=J.T@impulse;power_error=abs(float(impulse@matrix)-(float(qdot@generalized)+float(impulse@bias)))
 R=np.array(q["covariance_rotation"]);rot_nodes={x:R@v for x,v in nodes.items()};Jr,biasr,framesr=_operator(rot_nodes,R@center,ids,bary,.1,R@plane_n,R@plane_velocity);qdotr=np.concatenate([R@velocities[x] for x in sorted(nodes)]+[R@linear,R@angular]);rot_matrix=Jr@qdotr+biasr;component_cov=float(np.max(np.abs(rot_matrix-matrix)));rot_generalized=Jr.T@impulse;expected_generalized=np.concatenate([R@generalized[3*i:3*i+3] for i in range(9)]);impulse_cov=float(np.max(np.abs(rot_generalized-expected_generalized)));rotation_error=max(float(np.max(np.abs(R.T@R-np.eye(3)))),abs(float(np.linalg.det(R))-1));rank=int(np.linalg.matrix_rank(J,tol=1e-12));frame_error=max(max(f["orthonormality_error"] for f in frames),max(abs(f["frame_determinant"]-1) for f in frames))
 if rank!=q["expected_stacked_rank"] or frame_error>q["maximum_frame_error"] or kinematic>q["maximum_kinematic_error_m_s"] or normal_error>q["maximum_normal_velocity_error_m_s"] or power_error>q["maximum_power_error_w"] or max(rotation_error,component_cov,impulse_cov)>q["maximum_covariance_error"]:raise FreshContactJacobianError(f"fresh Jacobian certificate differs: rank={rank}, frame={frame_error}, kinematics={kinematic}, normal={normal_error}, power={power_error}, covariance={(rotation_error,component_cov,impulse_cov)}")
 r={"schema":"worldmodel.fresh-multibody-contact-frame-jacobian.v1","status":"fresh_contact_frames_and_jacobian_relinearized","gate_2_evidence_identity":GATE2,"fresh_contact_geometry_receipt_id":geometry["fresh_contact_geometry_receipt_id"],"fresh_multibody_state_receipt_id":geometry["fresh_multibody_state_receipt_id"],"query_id":q["query_id"],"state_sequence":state["state_sequence"],"generalized_velocity_dimension":27,"stacked_jacobian_shape":[6,27],"stacked_jacobian_rank":rank,"stacked_jacobian_nonzero_count":int(np.count_nonzero(np.abs(J)>1e-15)),"contact_frames":frames,"stacked_jacobian":J.tolist(),"affine_environment_velocity_bias_m_s":bias.tolist(),"matrix_contact_velocity_m_s":matrix.tolist(),"direct_contact_velocity_m_s":direct.tolist(),"maximum_frame_error":frame_error,"maximum_kinematic_error_m_s":kinematic,"maximum_normal_velocity_error_m_s":normal_error,"probe_contact_impulse_n_s":impulse.tolist(),"generalized_impulse":generalized.tolist(),"power_duality_error_w":power_error,"rotation_error":rotation_error,"rotation_component_covariance_error_m_s":component_cov,"rotation_generalized_impulse_covariance_error":impulse_cov,"mass_or_compliance_assembled":False,"contact_response_solved":False,"simulation_step_computed":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};r["fresh_contact_jacobian_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
