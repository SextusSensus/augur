from __future__ import annotations
import hashlib,itertools,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.deformable_contact_friction import DeformableContactFrictionError,compile_deformable_contact_step
from src.holonomic_closed_chain import HolonomicClosedChainError,V_KEYS,compile_holonomic_closed_chain

GATE7_EVIDENCE="1d901269582acec3e3ab99393e759ec754ff0a2c005e329ba806ffafc4bd2f1c"

class CoupledConstrainedUncertaintyError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.holonomic-closed-chain-evidence.v1" or value.get("gate")!=7 or value.get("status")!="pass" or stored!=GATE7_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise CoupledConstrainedUncertaintyError("Gate 7 evidence differs")
 return value

def _interval(value:Any,label:str)->tuple[float,float]:
 if not isinstance(value,list) or len(value)!=2 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in value):raise CoupledConstrainedUncertaintyError(label+" differs")
 lo,hi=map(float,value)
 if lo<=0 or hi<lo:raise CoupledConstrainedUncertaintyError(label+" differs")
 return lo,hi

def _configuration(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));fields={"schema","attachment_node_id","node_mass_scale_interval","joint_inertia_kg_m2_intervals","maximum_schur_condition_number","constraint_tolerance_m_s","authority"}
 if not isinstance(value,dict) or set(value)!=fields or value["schema"]!="worldmodel.coupled-constraint-uncertainty.v1" or not isinstance(value["attachment_node_id"],str) or not value["attachment_node_id"] or value["authority"]!=AUTHORITY:raise CoupledConstrainedUncertaintyError("coupling contract differs")
 value["node_mass_scale_interval"]=_interval(value["node_mass_scale_interval"],"node mass interval")
 if not isinstance(value["joint_inertia_kg_m2_intervals"],list) or len(value["joint_inertia_kg_m2_intervals"])!=4:raise CoupledConstrainedUncertaintyError("joint inertia intervals differ")
 value["joint_inertia_kg_m2_intervals"]=[_interval(x,"joint inertia interval") for x in value["joint_inertia_kg_m2_intervals"]];condition=value["maximum_schur_condition_number"];tolerance=value["constraint_tolerance_m_s"]
 if not isinstance(condition,(int,float)) or isinstance(condition,bool) or not math.isfinite(condition) or condition<=1 or not isinstance(tolerance,(int,float)) or isinstance(tolerance,bool) or not math.isfinite(tolerance) or tolerance<=0 or tolerance>1e-4:raise CoupledConstrainedUncertaintyError("solver thresholds differ")
 return value

def compile_coupled_constrained_uncertainty(gate1_path:Path,gate2_path:Path,gate3_path:Path,gate4_path:Path,gate5_path:Path,gate6_path:Path,gate7_path:Path,deformable_state_path:Path,contact_path:Path,closed_chain_state_path:Path,uncertainty_path:Path,time_step_s:float)->dict[str,Any]:
 _evidence(gate7_path);configuration=_configuration(uncertainty_path)
 try:contact=compile_deformable_contact_step(gate1_path,gate2_path,gate3_path,gate4_path,gate5_path,deformable_state_path,contact_path,time_step_s);chain=compile_holonomic_closed_chain(gate6_path,closed_chain_state_path)
 except (DeformableContactFrictionError,HolonomicClosedChainError,OSError,ValueError) as exc:raise CoupledConstrainedUncertaintyError(str(exc)) from exc
 deformable=contact["corrected_state"];chain_state=json.loads(closed_chain_state_path.read_text(encoding="utf-8"));fixed=set(deformable["boundary_conditions"]);free_labels=[];free_velocity=[];free_mass=[]
 for node in deformable["nodes"]:
  if node["node_id"] in fixed:continue
  for axis in range(3):free_labels.append(f'{node["node_id"]}:{"xyz"[axis]}');free_velocity.append(float(node["velocity_m_s"][axis]));free_mass.append(float(node["mass_kg"]))
 attachment=configuration["attachment_node_id"]
 if attachment in fixed or attachment not in [n["node_id"] for n in deformable["nodes"]]:raise CoupledConstrainedUncertaintyError("attachment node differs")
 attachment_columns=[free_labels.index(attachment+":x"),free_labels.index(attachment+":y")];jac=np.asarray(chain["constraint_jacobian_m_per_rad"],dtype=np.float64);endpoint_jac=np.zeros((2,4));endpoint_jac[:,:2]=jac[:,:2];nfree=len(free_labels);constraint=np.zeros((4,nfree+4));constraint[:2,nfree:]=jac;constraint[2,attachment_columns[0]]=1.;constraint[3,attachment_columns[1]]=1.;constraint[2:,nfree:]=-endpoint_jac
 qdot=np.asarray([chain_state["generalized_velocities"][k] for k in V_KEYS],dtype=np.float64);nominal=np.concatenate((np.asarray(free_velocity),qdot));tolerance=float(configuration["constraint_tolerance_m_s"]);condition_limit=float(configuration["maximum_schur_condition_number"])
 def solve(mass_scale:float,inertias:tuple[float,...])->dict[str,Any]:
  diagonal=np.concatenate((np.asarray(free_mass)*mass_scale,np.asarray(inertias)));inverse=1./diagonal;schur=(constraint*inverse)@constraint.T;condition=float(np.linalg.cond(schur))
  if not math.isfinite(condition) or condition>condition_limit:raise CoupledConstrainedUncertaintyError("Schur complement conditioning differs")
  multiplier=np.linalg.solve(schur,constraint@nominal);velocity=nominal-inverse*(constraint.T@multiplier);impulse=diagonal*(velocity-nominal);constraint_residual=constraint@velocity;stationarity=impulse+constraint.T@multiplier;initial_energy=.5*float(np.sum(diagonal*nominal*nominal));final_energy=.5*float(np.sum(diagonal*velocity*velocity));loss=initial_energy-final_energy;power=float(impulse@velocity);attachment_multiplier=multiplier[2:];node_impulse=-attachment_multiplier;mechanism_attachment=endpoint_jac.T@attachment_multiplier;action_reaction=mechanism_attachment+endpoint_jac.T@node_impulse
  if np.linalg.norm(constraint_residual)>tolerance or np.linalg.norm(stationarity)>1e-9 or loss < -1e-10*max(1.,initial_energy) or abs(power)>1e-9 or np.linalg.norm(action_reaction)>1e-10:raise CoupledConstrainedUncertaintyError("coupled KKT certificate differs")
  return {"node_mass_scale":mass_scale,"joint_inertias_kg_m2":list(inertias),"schur_condition_number":condition,"constraint_residual_norm_m_s":float(np.linalg.norm(constraint_residual)),"stationarity_residual_norm_n_s":float(np.linalg.norm(stationarity)),"initial_kinetic_energy_j":initial_energy,"final_kinetic_energy_j":final_energy,"constraint_projection_energy_loss_j":loss,"constraint_impulse_power_j":power,"attachment_action_reaction_residual_n_s":float(np.linalg.norm(action_reaction)),"solved_velocity":velocity,"constraint_multipliers":multiplier,"generalized_impulse":impulse,"node_attachment_impulse_n_s":node_impulse,"mechanism_attachment_generalized_impulse_n_m_s":mechanism_attachment}
 mass_interval=configuration["node_mass_scale_interval"];inertia_intervals=configuration["joint_inertia_kg_m2_intervals"];corner_parameters=list(itertools.product(mass_interval,*inertia_intervals));corner_results=[solve(float(p[0]),tuple(float(x) for x in p[1:])) for p in corner_parameters];mid_mass=sum(mass_interval)/2.;mid_inertias=tuple(sum(x)/2. for x in inertia_intervals);nominal_result=solve(mid_mass,mid_inertias)
 worst_constraint=max(x["constraint_residual_norm_m_s"] for x in corner_results);worst_stationarity=max(x["stationarity_residual_norm_n_s"] for x in corner_results);worst_condition=max(x["schur_condition_number"] for x in corner_results);minimum_loss=min(x["constraint_projection_energy_loss_j"] for x in corner_results);solved=nominal_result["solved_velocity"];coupled_deformable=copy_velocity_state(deformable,free_labels,solved[:nfree]);corner_summaries=[]
 for item in corner_results:corner_summaries.append({k:v for k,v in item.items() if k not in {"solved_velocity","constraint_multipliers","generalized_impulse","node_attachment_impulse_n_s","mechanism_attachment_generalized_impulse_n_m_s"}})
 out={"schema":"worldmodel.coupled-constrained-uncertainty-receipt.v1","status":"coupled_constraint_uncertainty_and_conservation_verified","gate7_evidence_identity":GATE7_EVIDENCE,"contact_step_receipt_id":contact["contact_step_receipt_id"],"closed_chain_receipt_id":chain["closed_chain_receipt_id"],"attachment_node_id":attachment,"deformable_velocity_order":free_labels,"mechanism_velocity_order":V_KEYS,"constraint_row_order":["loop_x","loop_y","attachment_x","attachment_y"],"constraint_matrix":constraint.tolist(),"scenario_count":len(corner_results),"corner_scenarios":corner_summaries,"nominal_node_mass_scale":mid_mass,"nominal_joint_inertias_kg_m2":list(mid_inertias),"nominal_solved_velocity":solved.tolist(),"nominal_constraint_multipliers":nominal_result["constraint_multipliers"].tolist(),"nominal_generalized_impulse":nominal_result["generalized_impulse"].tolist(),"nominal_node_attachment_impulse_n_s":nominal_result["node_attachment_impulse_n_s"].tolist(),"nominal_mechanism_attachment_generalized_impulse_n_m_s":nominal_result["mechanism_attachment_generalized_impulse_n_m_s"].tolist(),"nominal_initial_kinetic_energy_j":nominal_result["initial_kinetic_energy_j"],"nominal_final_kinetic_energy_j":nominal_result["final_kinetic_energy_j"],"nominal_projection_energy_loss_j":nominal_result["constraint_projection_energy_loss_j"],"worst_constraint_residual_m_s":worst_constraint,"worst_stationarity_residual_n_s":worst_stationarity,"worst_schur_condition_number":worst_condition,"minimum_projection_energy_loss_j":minimum_loss,"coupled_deformable_velocity_state":coupled_deformable,"uncertainty_all_corners_verified":True,"constraint_conservation_verified":True,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY}
 out["coupled_constraint_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out

def copy_velocity_state(state:dict[str,Any],labels:list[str],velocity:np.ndarray)->dict[str,Any]:
 value=json.loads(json.dumps(state));lookup={label:float(x) for label,x in zip(labels,velocity)}
 for node in value["nodes"]:
  for i,axis in enumerate("xyz"):
   key=node["node_id"]+":"+axis
   if key in lookup:node["velocity_m_s"][i]=lookup[key]
 return value
