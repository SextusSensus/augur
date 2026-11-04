from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.hyperelastic_energy_stress import HyperelasticMaterialError,compile_hyperelastic_energy_stress

GATE3_EVIDENCE="fb196bdd8d6e34285a68c37093252e2ddbcb73c131f2d4a8a520438980656566"

class TetrahedralForceTangentError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.hyperelastic-energy-stress-evidence.v1" or value.get("gate")!=3 or value.get("status")!="pass" or stored!=GATE3_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise TetrahedralForceTangentError("Gate 3 evidence differs")
 return value

def _clean(v:np.ndarray,threshold:float=1e-10)->list[Any]:
 a=np.asarray(v,dtype=np.float64);a[np.abs(a)<threshold]=0.;return a.tolist()

def compile_tetrahedral_internal_force_tangent(gate1_path:Path,gate2_path:Path,gate3_path:Path,state_path:Path)->dict[str,Any]:
 _evidence(gate3_path)
 try:constitutive=compile_hyperelastic_energy_stress(gate1_path,gate2_path,state_path)
 except (HyperelasticMaterialError,OSError,ValueError) as exc:raise TetrahedralForceTangentError(str(exc)) from exc
 state=json.loads(state_path.read_text(encoding="utf-8"));reference=np.asarray([n["reference_position_m"] for n in state["nodes"]],dtype=np.float64);current=np.asarray([n["position_m"] for n in state["nodes"]],dtype=np.float64)
 dm=np.column_stack((reference[1]-reference[0],reference[2]-reference[0],reference[3]-reference[0]));inv_dm=np.linalg.inv(dm);gradients=np.vstack((-np.sum(inv_dm,axis=0),inv_dm));volume=abs(float(np.linalg.det(dm)))/6.
 f=np.column_stack((current[1]-current[0],current[2]-current[0],current[3]-current[0]))@inv_dm;j=float(np.linalg.det(f));finv_t=np.linalg.inv(f).T;mu=float(constitutive["lame_mu_pa"]);lam=float(constitutive["lame_lambda_pa"]);log_j=math.log(j);p=np.asarray(constitutive["first_piola_kirchhoff_stress_pa"],dtype=np.float64)
 energy_gradient=np.asarray([volume*(p@g) for g in gradients]);restoring=-energy_gradient
 tangent=np.zeros((12,12),dtype=np.float64)
 for a in range(4):
  for b in range(4):
   block=np.zeros((3,3),dtype=np.float64)
   for i in range(3):
    for k in range(3):
     total=0.
     for jj in range(3):
      for ll in range(3):
       elasticity=mu*(1. if i==k and jj==ll else 0.)+lam*finv_t[i,jj]*finv_t[k,ll]+(mu-lam*log_j)*finv_t[i,ll]*finv_t[k,jj]
       total+=gradients[a,jj]*elasticity*gradients[b,ll]
     block[i,k]=volume*total
   tangent[3*a:3*a+3,3*b:3*b+3]=block
 symmetry=float(np.linalg.norm(tangent-tangent.T,ord="fro"));net=np.sum(restoring,axis=0);net_norm=float(np.linalg.norm(net));moment=np.sum(np.cross(current,restoring),axis=0);moment_norm=float(np.linalg.norm(moment));scale=max(1.,float(np.linalg.norm(tangent,ord="fro")),float(np.linalg.norm(restoring)))
 translation_residuals=[]
 for axis in range(3):
  mode=np.zeros(12);mode[axis::3]=1.;translation_residuals.append(float(np.linalg.norm(tangent@mode)))
 eigenvalues=np.linalg.eigvalsh(.5*(tangent+tangent.T))
 if not np.all(np.isfinite(tangent)) or not np.all(np.isfinite(restoring)) or symmetry>1e-9*scale or net_norm>1e-9*scale or moment_norm>1e-9*scale or max(translation_residuals)>1e-9*scale:raise TetrahedralForceTangentError("element force or tangent verification differs")
 out={"schema":"worldmodel.tetrahedral-internal-force-tangent-receipt.v1","status":"element_force_and_consistent_tangent_verified","gate3_evidence_identity":GATE3_EVIDENCE,"hyperelastic_receipt_id":constitutive["hyperelastic_receipt_id"],"state_contract_receipt_id":constitutive["state_contract_receipt_id"],"state_id":constitutive["state_id"],"element_id":state["tetrahedron"]["element_id"],"node_ids":state["tetrahedron"]["node_ids"],"reference_shape_gradients_m_inv":_clean(gradients),"reference_volume_m3":volume,"element_energy_j":constitutive["element_strain_energy_j"],"potential_energy_gradient_n":_clean(energy_gradient),"restoring_internal_force_n":_clean(restoring),"consistent_energy_hessian_n_m":_clean(tangent),"restoring_force_tangent_n_m":_clean(-tangent),"net_internal_force_n":_clean(net),"net_internal_force_norm_n":net_norm,"net_internal_moment_n_m":_clean(moment),"net_internal_moment_norm_n_m":moment_norm,"tangent_symmetry_residual_n_m":symmetry,"translation_null_residuals_n_m":translation_residuals,"symmetric_tangent_eigenvalues_n_m":[float(x) for x in eigenvalues],"repository_fixture_only":True,"authority":AUTHORITY,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 out["force_tangent_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
