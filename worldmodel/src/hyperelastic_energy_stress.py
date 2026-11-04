from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.objective_tetrahedral_deformation import ObjectiveDeformationError,compile_objective_deformation

GATE2_EVIDENCE="3f5f6bcaf208ff9aac8ef4c1826ed696457a23496ace950be816b32f2abb5969"

class HyperelasticMaterialError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.objective-tetrahedral-deformation-evidence.v1" or value.get("gate")!=2 or value.get("status")!="pass" or stored!=GATE2_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise HyperelasticMaterialError("Gate 2 evidence differs")
 return value

def _matrix(v:np.ndarray)->list[list[float]]:
 return [[0.0 if abs(float(x))<1e-12 else float(x) for x in row] for row in v]

def compile_hyperelastic_energy_stress(gate1_path:Path,gate2_path:Path,state_path:Path)->dict[str,Any]:
 _evidence(gate2_path)
 try:kinematics=compile_objective_deformation(gate1_path,state_path)
 except (ObjectiveDeformationError,OSError,ValueError) as exc:raise HyperelasticMaterialError(str(exc)) from exc
 state=json.loads(state_path.read_text(encoding="utf-8"));material=state["material"]
 young=float(material["young_modulus_pa"]);nu=float(material["poisson_ratio"])
 mu=young/(2.*(1.+nu));lam=young*nu/((1.+nu)*(1.-2.*nu))
 f=np.asarray(kinematics["deformation_gradient"],dtype=np.float64);j=float(kinematics["jacobian_determinant"])
 if material["model"]!="isotropic_hyperelastic" or not math.isfinite(mu) or not math.isfinite(lam) or mu<=0 or lam+2.*mu/3.<=0 or j<=1e-12:raise HyperelasticMaterialError("material stability differs")
 log_j=math.log(j);i1=float(np.sum(f*f));finv_t=np.linalg.inv(f).T
 energy_density=.5*mu*(i1-3.)-mu*log_j+.5*lam*log_j*log_j
 first_piola=mu*(f-finv_t)+lam*log_j*finv_t
 second_piola=np.linalg.solve(f,first_piola)
 cauchy=(first_piola@f.T)/j
 x=np.asarray([n["reference_position_m"] for n in state["nodes"]],dtype=np.float64)
 volume=abs(float(np.linalg.det(np.column_stack((x[1]-x[0],x[2]-x[0],x[3]-x[0])))))/6.
 total_energy=energy_density*volume
 p_identity=float(np.linalg.norm(first_piola-(j*cauchy@finv_t),ord="fro"))
 s_identity=float(np.linalg.norm(first_piola-f@second_piola,ord="fro"))
 s_sym=float(np.linalg.norm(second_piola-second_piola.T,ord="fro"));sigma_sym=float(np.linalg.norm(cauchy-cauchy.T,ord="fro"))
 scale=max(1.,float(np.linalg.norm(first_piola,ord="fro")),float(np.linalg.norm(cauchy,ord="fro")))
 if not all(math.isfinite(x) for x in (energy_density,total_energy,p_identity,s_identity,s_sym,sigma_sym)) or energy_density < -1e-8*max(1.,young) or max(p_identity,s_identity,s_sym,sigma_sym)>1e-9*scale:raise HyperelasticMaterialError("constitutive verification differs")
 out={"schema":"worldmodel.hyperelastic-energy-stress-receipt.v1","status":"hyperelastic_constitutive_law_verified","gate2_evidence_identity":GATE2_EVIDENCE,"objective_deformation_receipt_id":kinematics["objective_deformation_receipt_id"],"state_contract_receipt_id":kinematics["state_contract_receipt_id"],"state_id":kinematics["state_id"],"material_model":"compressible_isotropic_neo_hookean","young_modulus_pa":young,"poisson_ratio":nu,"lame_lambda_pa":lam,"lame_mu_pa":mu,"jacobian_determinant":j,"first_invariant_i1":i1,"log_jacobian":log_j,"strain_energy_density_j_m3":energy_density,"reference_volume_m3":volume,"element_strain_energy_j":total_energy,"first_piola_kirchhoff_stress_pa":_matrix(first_piola),"second_piola_kirchhoff_stress_pa":_matrix(second_piola),"cauchy_stress_pa":_matrix(cauchy),"piola_cauchy_identity_residual_pa":p_identity,"first_second_piola_identity_residual_pa":s_identity,"second_piola_symmetry_residual_pa":s_sym,"cauchy_symmetry_residual_pa":sigma_sym,"repository_fixture_only":True,"authority":AUTHORITY,"internal_force_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 out["hyperelastic_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
