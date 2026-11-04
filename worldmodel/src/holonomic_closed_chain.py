from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical

GATE6_EVIDENCE="fc7e8cc45bff058d4695b963500d28fa0c69b6c7a84a0c83c089465cb946ac65"
FRAME={"frame_id":"world","handedness":"right","planar_axes":["x","y"],"position_unit":"m","angle_unit":"rad","angular_velocity_unit":"rad/s"}
Q_KEYS=["left_base_rad","left_elbow_rad","right_base_rad","right_elbow_rad"]
V_KEYS=["left_base_rad_s","left_elbow_rad_s","right_base_rad_s","right_elbow_rad_s"]
LINK_KEYS=["left_proximal_m","left_distal_m","right_proximal_m","right_distal_m"]

class HolonomicClosedChainError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.deformable-contact-friction-evidence.v1" or value.get("gate")!=6 or value.get("status")!="pass" or stored!=GATE6_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise HolonomicClosedChainError("Gate 6 evidence differs")
 return value

def _finite(value:Any,label:str)->float:
 if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise HolonomicClosedChainError(label+" differs")
 return float(value)

def _vec2(value:Any,label:str)->np.ndarray:
 if not isinstance(value,list) or len(value)!=2:raise HolonomicClosedChainError(label+" differs")
 return np.asarray([_finite(x,label) for x in value],dtype=np.float64)

def _kinematics(anchors:tuple[np.ndarray,np.ndarray],lengths:np.ndarray,q:np.ndarray):
 left,right=anchors;l1,l2,l3,l4=lengths
 e=lambda a:np.array([math.cos(a),math.sin(a)]);d=lambda a:np.array([-math.sin(a),math.cos(a)])
 left_elbow=left+l1*e(q[0]);left_end=left_elbow+l2*e(q[0]+q[1]);right_elbow=right+l3*e(q[2]);right_end=right_elbow+l4*e(q[2]+q[3]);phi=left_end-right_end
 jac=np.column_stack((l1*d(q[0])+l2*d(q[0]+q[1]),l2*d(q[0]+q[1]),-(l3*d(q[2])+l4*d(q[2]+q[3])),-l4*d(q[2]+q[3])))
 return left_elbow,left_end,right_elbow,right_end,phi,jac

def compile_holonomic_closed_chain(gate6_path:Path,state_path:Path)->dict[str,Any]:
 _evidence(gate6_path);value=json.loads(state_path.read_text(encoding="utf-8"));fields={"schema","mechanism_id","frame","anchors","links","generalized_coordinates","generalized_velocities","closure_tolerance_m","velocity_tolerance_m_s","authority"}
 if not isinstance(value,dict) or set(value)!=fields or value["schema"]!="worldmodel.planar-two-branch-closed-chain.v1" or not isinstance(value["mechanism_id"],str) or not value["mechanism_id"] or value["frame"]!=FRAME or value["authority"]!=AUTHORITY:raise HolonomicClosedChainError("closed-chain contract differs")
 if not isinstance(value["anchors"],dict) or set(value["anchors"])!={"left_m","right_m"} or not isinstance(value["links"],dict) or set(value["links"])!=set(LINK_KEYS) or not isinstance(value["generalized_coordinates"],dict) or set(value["generalized_coordinates"])!=set(Q_KEYS) or not isinstance(value["generalized_velocities"],dict) or set(value["generalized_velocities"])!=set(V_KEYS):raise HolonomicClosedChainError("closed-chain fields differ")
 anchors=(_vec2(value["anchors"]["left_m"],"left anchor"),_vec2(value["anchors"]["right_m"],"right anchor"));lengths=np.asarray([_finite(value["links"][k],k) for k in LINK_KEYS]);q=np.asarray([_finite(value["generalized_coordinates"][k],k) for k in Q_KEYS]);velocity=np.asarray([_finite(value["generalized_velocities"][k],k) for k in V_KEYS]);closure_tol=_finite(value["closure_tolerance_m"],"closure tolerance");velocity_tol=_finite(value["velocity_tolerance_m_s"],"velocity tolerance")
 if np.any(lengths<=0) or np.any(lengths>100.) or closure_tol<=0 or closure_tol>1e-3 or velocity_tol<=0 or velocity_tol>1e-3 or np.linalg.norm(anchors[1]-anchors[0])<=1e-12:raise HolonomicClosedChainError("closed-chain dimensions differ")
 left_elbow,left_end,right_elbow,right_end,phi,jac=_kinematics(anchors,lengths,q);singular=np.linalg.svd(jac,compute_uv=False);rank=int(np.linalg.matrix_rank(jac,tol=1e-10));closure_norm=float(np.linalg.norm(phi));velocity_residual=jac@velocity;velocity_norm=float(np.linalg.norm(velocity_residual))
 if rank!=2 or singular[-1]<=1e-10 or closure_norm>closure_tol or velocity_norm>velocity_tol:raise HolonomicClosedChainError("loop closure or Jacobian rank differs")
 _,_,vt=np.linalg.svd(jac,full_matrices=True);nullspace=vt[2:].T;gram=jac@jac.T;projector=np.eye(4)-jac.T@np.linalg.solve(gram,jac);projector_sym=float(np.linalg.norm(projector-projector.T));projector_idem=float(np.linalg.norm(projector@projector-projector));null_residual=float(np.linalg.norm(jac@nullspace));orthonormality=float(np.linalg.norm(nullspace.T@nullspace-np.eye(2)))
 if max(projector_sym,projector_idem,null_residual,orthonormality)>1e-10:raise HolonomicClosedChainError("constraint subspace verification differs")
 out={"schema":"worldmodel.holonomic-closed-chain-receipt.v1","status":"closed_chain_constraint_and_jacobian_verified","gate6_evidence_identity":GATE6_EVIDENCE,"mechanism_id":value["mechanism_id"],"coordinate_order":Q_KEYS,"velocity_order":V_KEYS,"left_elbow_position_m":left_elbow.tolist(),"left_endpoint_position_m":left_end.tolist(),"right_elbow_position_m":right_elbow.tolist(),"right_endpoint_position_m":right_end.tolist(),"closure_residual_m":phi.tolist(),"closure_residual_norm_m":closure_norm,"constraint_jacobian_m_per_rad":jac.tolist(),"jacobian_rank":rank,"jacobian_singular_values_m_per_rad":singular.tolist(),"jacobian_condition_number":float(singular[0]/singular[-1]),"constraint_velocity_m_s":velocity_residual.tolist(),"constraint_velocity_norm_m_s":velocity_norm,"nullspace_basis":nullspace.tolist(),"nullspace_residual_m_per_rad":null_residual,"nullspace_orthonormality_residual":orthonormality,"constraint_projector":projector.tolist(),"projector_symmetry_residual":projector_sym,"projector_idempotence_residual":projector_idem,"repository_fixture_only":True,"authority":AUTHORITY,"constraint_solve_executed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 out["closed_chain_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
