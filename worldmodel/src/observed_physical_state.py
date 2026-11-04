"""Bounded kinematic observation and active mass/friction identification."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def estimate_kinematic_state(timestamps,body_positions,contact_gaps,observation_bound):
 t=np.asarray(timestamps,float);positions=np.asarray(body_positions,float);gaps=np.asarray(contact_gaps,float)
 if t.ndim!=1 or len(t)<5 or positions.ndim!=3 or positions.shape[0]!=len(t)or positions.shape[2]!=2 or gaps.ndim!=2 or gaps.shape[0]!=len(t)or not np.isfinite(t).all()or not np.isfinite(positions).all()or not np.isfinite(gaps).all()or np.any(np.diff(t)<=0)or not np.isfinite(observation_bound)or observation_bound<0:raise ContractValidationError("kinematic observation differs")
 centered=t-t.mean();den=float(centered@centered)
 if den<=0:raise ContractValidationError("kinematic time excitation differs")
 weights=centered/den;velocity=np.tensordot(weights,positions,axes=(0,0));velocity_bound=float(observation_bound*np.sum(np.abs(weights)));authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 return{"schema_version":"worldmodel-observed-kinematics/1.0","status":"valid_bounded_kinematic_state","velocities":velocity,"gaps":gaps[-1].copy(),"velocity_half_width":velocity_bound,"gap_half_width":float(observation_bound),"samples":len(t),"time_span":float(t[-1]-t[0]),"authority":authority}
def identify_mass_friction(probes,max_normalized_residual=.05):
 required={"free_force","free_acceleration","slide_force","slide_acceleration","slide_velocity","gravity","acceleration_noise_bound"}
 if set(probes)!=required:raise ContractValidationError("mechanism probe schema differs")
 ff=np.asarray(probes["free_force"],float);fa=np.asarray(probes["free_acceleration"],float);sf=np.asarray(probes["slide_force"],float);sa=np.asarray(probes["slide_acceleration"],float);sv=np.asarray(probes["slide_velocity"],float);g=float(probes["gravity"]);eps=float(probes["acceleration_noise_bound"])
 if any(x.ndim!=1 for x in(ff,fa,sf,sa,sv))or len(ff)<5 or len(sf)<6 or ff.shape!=fa.shape or sf.shape!=sa.shape or sf.shape!=sv.shape or not all(np.isfinite(x).all()for x in(ff,fa,sf,sa,sv))or g<=0 or eps<0 or np.sum(ff*ff)<=1e-8 or not(np.any(sv>0)and np.any(sv<0)):raise ContractValidationError("mechanism probes lack excitation")
 inverse_mass=float(ff@fa/(ff@ff));inverse_error=float(eps*np.sum(np.abs(ff))/(ff@ff))
 if inverse_mass<=inverse_error or inverse_mass<=0:raise ContractValidationError("identified inverse mass is unsupported")
 mass=1/inverse_mass;mass_interval=np.array([1/(inverse_mass+inverse_error),1/(inverse_mass-inverse_error)]);sign=np.sign(sv);mu=float(np.mean(sign*(sf/mass-sa)/g));mu_end=np.array([np.mean(sign*(sf/x-sa)/g)for x in mass_interval]);mu_interval=np.array([min(mu_end)-eps/g,max(mu_end)+eps/g]);free_residual=float(np.sqrt(np.mean((fa-ff/mass)**2)));slide_residual=float(np.sqrt(np.mean((sa-(sf/mass-mu*g*sign))**2)));scale=max(float(np.sqrt(np.mean(np.concatenate((fa,sa))**2))),1e-9);normalized=max(free_residual,slide_residual)/scale
 if not 0<=mu<=1.5 or normalized>max_normalized_residual:raise ContractValidationError("identified mechanism residual or friction differs")
 return{"schema_version":"worldmodel-identified-mechanism/1.0","status":"valid_identified_mechanism","mass":mass,"mass_interval":mass_interval,"friction":mu,"friction_interval":mu_interval,"free_rows":len(ff),"slide_rows":len(sf),"force_excitation":float(ff@ff),"free_residual":free_residual,"slide_residual":slide_residual,"normalized_residual":normalized,"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
def consume_single_body_estimates(kinematic,mechanism):
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if kinematic.get("status")!="valid_bounded_kinematic_state"or mechanism.get("status")!="valid_identified_mechanism"or np.asarray(kinematic["velocities"]).shape!=(1,2)or np.asarray(kinematic["gaps"]).shape!=(1,):return{"status":"abstained_observed_state","inputs":None,"authority":authority}
 gap=float(kinematic["gaps"][0]);bound=float(kinematic["gap_half_width"])
 if gap < -bound:return{"status":"abstained_observed_state","inputs":None,"authority":authority}
 return{"status":"valid_observed_chain_inputs","inputs":{"masses":np.array([mechanism["mass"]]),"velocities":np.asarray(kinematic["velocities"],float).copy(),"gaps":np.array([max(0.,gap)]),"friction":np.array([mechanism["friction"]])},"gap_projection_correction":max(0.,-gap),"authority":authority}
__all__=["estimate_kinematic_state","identify_mass_friction","consume_single_body_estimates"]
