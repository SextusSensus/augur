from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical,compile_deformable_state_contract
GATE1_EVIDENCE="1edc834c86157765d1d8ea8a72b2a62c1404b11213c11b6b121fa2946b9212af"
class ObjectiveDeformationError(ValueError):pass
def evidence(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text(encoding="utf-8"));stored=v.get("evidence_identity");u=dict(v);u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round645.deformable-physical-state-contract-evidence.v1" or v.get("gate")!=1 or v.get("status")!="pass" or stored!=GATE1_EVIDENCE or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise ObjectiveDeformationError("Gate 1 evidence differs")
 return v
def matrix_columns(nodes:list[dict[str,Any]],field:str)->np.ndarray:
 x=[np.asarray(n[field],dtype=np.float64) for n in nodes];return np.column_stack((x[1]-x[0],x[2]-x[0],x[3]-x[0]))
def clean_matrix(v:np.ndarray)->list[list[float]]:
 return [[0.0 if abs(float(x))<1e-15 else float(x) for x in row] for row in v]
def compile_objective_deformation(gate1_path:Path,state_path:Path)->dict[str,Any]:
 prior=evidence(gate1_path)
 try:state_receipt=compile_deformable_state_contract(state_path)
 except (ValueError,OSError) as exc:raise ObjectiveDeformationError(str(exc)) from exc
 state=json.loads(state_path.read_text(encoding="utf-8"));nodes=state["nodes"];dm=matrix_columns(nodes,"reference_position_m");ds=matrix_columns(nodes,"position_m")
 det_dm=float(np.linalg.det(dm));condition=float(np.linalg.cond(dm))
 if not math.isfinite(condition) or condition>1e12 or det_dm<=1e-15:raise ObjectiveDeformationError("reference edge matrix differs")
 f=ds@np.linalg.inv(dm);j=float(np.linalg.det(f))
 if not math.isfinite(j) or j<=1e-12:raise ObjectiveDeformationError("current tetrahedron is singular or inverted")
 u,s,vt=np.linalg.svd(f,full_matrices=True);correction=np.eye(3);correction[2,2]=1. if np.linalg.det(u@vt)>=0 else -1.;rotation=u@correction@vt;stretch=rotation.T@f;c=f.T@f;green=.5*(c-np.eye(3));reconstructed=rotation@stretch
 orthogonality=float(np.linalg.norm(rotation.T@rotation-np.eye(3),ord="fro"));proper_det=float(np.linalg.det(rotation));stretch_symmetry=float(np.linalg.norm(stretch-stretch.T,ord="fro"));residual=float(np.linalg.norm(reconstructed-f,ord="fro"));strain_norm=float(np.linalg.norm(green,ord="fro"))
 tolerance=1e-10*max(1.,float(np.linalg.norm(f,ord="fro")))
 if orthogonality>tolerance or abs(proper_det-1.)>tolerance or stretch_symmetry>tolerance or residual>tolerance or np.min(np.linalg.eigvalsh(stretch))<=0:raise ObjectiveDeformationError("polar decomposition verification differs")
 out={"schema":"worldmodel.objective-tetrahedral-deformation-receipt.v1","status":"objective_deformation_verified","gate1_evidence_identity":GATE1_EVIDENCE,"state_contract_receipt_id":state_receipt["state_contract_receipt_id"],"state_id":state_receipt["state_id"],"reference_edge_matrix_m":clean_matrix(dm),"current_edge_matrix_m":clean_matrix(ds),"deformation_gradient":clean_matrix(f),"jacobian_determinant":j,"proper_rotation":clean_matrix(rotation),"right_stretch":clean_matrix(stretch),"right_cauchy_green":clean_matrix(c),"green_lagrange_strain":clean_matrix(green),"principal_stretches":[float(x) for x in s],"reference_condition_number":condition,"rotation_determinant":proper_det,"rotation_orthogonality_residual":orthogonality,"stretch_symmetry_residual":stretch_symmetry,"polar_reconstruction_residual":residual,"green_strain_frobenius_norm":strain_norm,"objectivity_quantities_published":True,"repository_fixture_only":True,"authority":AUTHORITY,"stress_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["objective_deformation_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
