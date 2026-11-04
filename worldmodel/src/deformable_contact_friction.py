from __future__ import annotations
import copy,hashlib,json,math,tempfile
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.implicit_deformable_integration import ImplicitDeformableIntegrationError,compile_implicit_deformable_step
from src.tetrahedral_internal_force_tangent import TetrahedralForceTangentError,compile_tetrahedral_internal_force_tangent

GATE5_EVIDENCE="2b2625c05641f560963f4774310913b6e7e35eba92b38fec4e1dec034fc0b8c6"

class DeformableContactFrictionError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.implicit-deformable-integration-evidence.v1" or value.get("gate")!=5 or value.get("status")!="pass" or stored!=GATE5_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise DeformableContactFrictionError("Gate 5 evidence differs")
 return value

def _contact(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));fields={"schema","plane_id","unit_normal","offset_m","friction_coefficient","activation_tolerance_m"}
 if not isinstance(value,dict) or set(value)!=fields or value["schema"]!="worldmodel.deformable-contact-plane.v1" or not isinstance(value["plane_id"],str) or not value["plane_id"]:raise DeformableContactFrictionError("contact contract differs")
 normal=np.asarray(value["unit_normal"],dtype=np.float64) if isinstance(value["unit_normal"],list) and len(value["unit_normal"])==3 else np.asarray([])
 numeric=[value["offset_m"],value["friction_coefficient"],value["activation_tolerance_m"]]
 if normal.shape!=(3,) or not np.all(np.isfinite(normal)) or abs(float(np.linalg.norm(normal))-1.)>1e-12 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in numeric) or value["friction_coefficient"]<0 or value["friction_coefficient"]>10 or value["activation_tolerance_m"]<0 or value["activation_tolerance_m"]>1e-3:raise DeformableContactFrictionError("contact parameters differ")
 return value

def compile_deformable_contact_step(gate1_path:Path,gate2_path:Path,gate3_path:Path,gate4_path:Path,gate5_path:Path,state_path:Path,contact_path:Path,time_step_s:float,max_iterations:int=30)->dict[str,Any]:
 _evidence(gate5_path);contact=_contact(contact_path);state=json.loads(state_path.read_text(encoding="utf-8"));normal=np.asarray(contact["unit_normal"],dtype=np.float64);offset=float(contact["offset_m"]);mu=float(contact["friction_coefficient"]);tol=float(contact["activation_tolerance_m"]);fixed=set(state["boundary_conditions"])
 for node in state["nodes"]:
  gap=float(normal@np.asarray(node["position_m"],dtype=np.float64)-offset)
  if gap < -tol:raise DeformableContactFrictionError("initial state penetrates contact plane")
 try:predictor=compile_implicit_deformable_step(gate1_path,gate2_path,gate3_path,gate4_path,state_path,time_step_s,max_iterations)
 except (ImplicitDeformableIntegrationError,OSError,ValueError) as exc:raise DeformableContactFrictionError(str(exc)) from exc
 corrected=copy.deepcopy(predictor["next_state"]);contacts=[];total_impulse=np.zeros(3);predictor_ke=0.;corrected_ke=0.
 for index,(initial,node) in enumerate(zip(state["nodes"],corrected["nodes"])):
  mass=float(initial["mass_kg"]);x0=np.asarray(initial["position_m"],dtype=np.float64);xstar=np.asarray(node["position_m"],dtype=np.float64);vstar=np.asarray(node["velocity_m_s"],dtype=np.float64);gapstar=float(normal@xstar-offset)
  if initial["node_id"] in fixed or gapstar>=-tol:continue
  required_normal_velocity=float((offset-normal@x0)/time_step_s);normal_velocity=float(normal@vstar);normal_impulse=mass*(required_normal_velocity-normal_velocity)
  if normal_impulse < -1e-9:raise DeformableContactFrictionError("normal impulse sign differs")
  normal_impulse=max(0.,normal_impulse);tangent_velocity=vstar-normal_velocity*normal;tangent_speed=float(np.linalg.norm(tangent_velocity));stick_demand=mass*tangent_speed;friction_limit=mu*normal_impulse
  if tangent_speed<=1e-15:tangent_impulse=np.zeros(3);regime="sticking"
  else:
   magnitude=min(stick_demand,friction_limit);tangent_impulse=-magnitude*tangent_velocity/tangent_speed;regime="sticking" if stick_demand<=friction_limit+1e-10 else "sliding"
  impulse=normal_impulse*normal+tangent_impulse;velocity=vstar+impulse/mass;position=xstar+time_step_s*impulse/mass;node["velocity_m_s"]=[float(x) for x in velocity];node["position_m"]=[float(x) for x in position];final_gap=float(normal@position-offset);cone_slack=friction_limit-float(np.linalg.norm(tangent_impulse));complementarity=normal_impulse*final_gap
  predictor_ke+=.5*mass*float(vstar@vstar);corrected_ke+=.5*mass*float(velocity@velocity);total_impulse+=impulse
  contacts.append({"node_id":initial["node_id"],"predicted_gap_m":gapstar,"final_gap_m":final_gap,"normal_velocity_before_m_s":normal_velocity,"normal_velocity_after_m_s":float(normal@velocity),"normal_impulse_n_s":normal_impulse,"tangent_impulse_n_s":[float(x) for x in tangent_impulse],"tangent_impulse_norm_n_s":float(np.linalg.norm(tangent_impulse)),"friction_limit_n_s":friction_limit,"friction_cone_slack_n_s":cone_slack,"normal_complementarity_n_s_m":complementarity,"regime":regime,"impulse_n_s":[float(x) for x in impulse]})
 if any(c["final_gap_m"] < -max(tol,1e-12) or c["normal_impulse_n_s"]<0 or c["friction_cone_slack_n_s"] < -1e-9 or abs(c["normal_complementarity_n_s_m"])>1e-8 for c in contacts):raise DeformableContactFrictionError("contact complementarity differs")
 with tempfile.TemporaryDirectory(prefix="wm645-contact-") as temporary:
  corrected_path=Path(temporary)/"corrected.json";corrected_path.write_bytes(canonical(corrected))
  try:validation=compile_tetrahedral_internal_force_tangent(gate1_path,gate2_path,gate3_path,corrected_path)
  except (TetrahedralForceTangentError,OSError,ValueError) as exc:raise DeformableContactFrictionError("contact correction invalidates deformable state") from exc
 dissipation=predictor_ke-corrected_ke
 if dissipation < -1e-9*max(1.,predictor_ke):raise DeformableContactFrictionError("contact increases kinetic energy")
 out={"schema":"worldmodel.deformable-contact-friction-receipt.v1","status":"unilateral_contact_and_coulomb_friction_verified","gate5_evidence_identity":GATE5_EVIDENCE,"implicit_step_receipt_id":predictor["implicit_step_receipt_id"],"corrected_force_tangent_receipt_id":validation["force_tangent_receipt_id"],"state_id":state["state_id"],"plane_id":contact["plane_id"],"unit_normal":contact["unit_normal"],"offset_m":offset,"friction_coefficient":mu,"time_step_s":float(time_step_s),"contact_count":len(contacts),"contacts":contacts,"total_contact_impulse_n_s":[float(x) for x in total_impulse],"contacted_predictor_kinetic_energy_j":predictor_ke,"contacted_corrected_kinetic_energy_j":corrected_ke,"contact_kinetic_dissipation_j":dissipation,"maximum_final_penetration_m":max([max(0.,-c["final_gap_m"]) for c in contacts],default=0.),"minimum_friction_cone_slack_n_s":min([c["friction_cone_slack_n_s"] for c in contacts],default=0.),"corrected_state":corrected,"simulation_step_computed":True,"repository_fixture_only":True,"authority":AUTHORITY,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 out["contact_step_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
