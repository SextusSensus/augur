from __future__ import annotations
import hashlib,itertools,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical
from src.global_tetrahedral_mechanics_assembly import compile_global_tetrahedral_assembly
from src.sparse_global_mechanics_operator import SparseGlobalOperatorError,compile_sparse_global_mechanics_operator

GATE4_EVIDENCE="60c83599f309ca7b6038c68f0536548eb852e73e58b488dc9f4a856af60b879d"
GATE7_EVIDENCE="e6abb995d1e775a0455447bb848b3a7ee36c292fa91c4085c4b2b4d5b5554781"
class MeshUncertaintyConvergenceError(ValueError):pass
def _evidence(path:Path,schema:str,gate:int,identity:str)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!=schema or value.get("gate")!=gate or value.get("status")!="pass" or stored!=identity or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise MeshUncertaintyConvergenceError(f"Gate {gate} evidence differs")
 return value
def _dense(csr:dict[str,Any])->np.ndarray:
 out=np.zeros(csr["shape"])
 for i in range(csr["shape"][0]):
  for j in range(csr["row_ptr"][i],csr["row_ptr"][i+1]):out[i,csr["column_indices"][j]]=csr["values"][j]
 return out
def _finite(value:Any,label:str)->float:
 if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise MeshUncertaintyConvergenceError(label+" differs")
 return float(value)
def _interval(value:Any,label:str)->tuple[float,float]:
 if not isinstance(value,list) or len(value)!=2:raise MeshUncertaintyConvergenceError(label+" differs")
 low,high=map(lambda x:_finite(x,label),value)
 if not 0<low<=high:raise MeshUncertaintyConvergenceError(label+" differs")
 return low,high
def _midpoint(m:np.ndarray,k:np.ndarray,u:np.ndarray,v:np.ndarray,h:float)->tuple[np.ndarray,np.ndarray]:
 n=len(u);block=np.block([[np.eye(n),-.5*h*np.eye(n)],[.5*h*k,m]]);rhs=np.concatenate((u+.5*h*v,m@v-.5*h*k@u));state=np.linalg.solve(block,rhs);return state[:n],state[n:]
def _integrate(m:np.ndarray,k:np.ndarray,u0:np.ndarray,v0:np.ndarray,horizon:float,steps:int)->tuple[np.ndarray,np.ndarray,float,float]:
 h=horizon/steps;u=u0.copy();v=v0.copy();e0=.5*float(v@m@v)+.5*float(u@k@u);maximum=0.
 for _ in range(steps):u,v=_midpoint(m,k,u,v,h);energy=.5*float(v@m@v)+.5*float(u@k@u);maximum=max(maximum,abs(energy-e0))
 uf,vf=u.copy(),v.copy()
 for _ in range(steps):u,v=_midpoint(m,k,u,v,-h)
 reversal=max(float(np.linalg.norm(u-u0)),float(np.linalg.norm(v-v0)));return uf,vf,maximum,reversal
def _exact(m:np.ndarray,k:np.ndarray,u0:np.ndarray,v0:np.ndarray,t:float)->tuple[np.ndarray,np.ndarray,np.ndarray]:
 l=np.linalg.cholesky(m);a=np.linalg.solve(l,k)@np.linalg.inv(l.T);values,q=np.linalg.eigh(.5*(a+a.T))
 if np.min(values)<=0:raise MeshUncertaintyConvergenceError("constrained spectrum is not positive")
 omega=np.sqrt(values);y0=l.T@u0;w0=l.T@v0;alpha=q.T@y0;beta=q.T@w0;y=q@(np.cos(omega*t)*alpha+np.sin(omega*t)*beta/omega);ydot=q@(-omega*np.sin(omega*t)*alpha+np.cos(omega*t)*beta);return np.linalg.solve(l.T,y),np.linalg.solve(l.T,ydot),omega

def compile_mesh_uncertainty_convergence(gate1_path:Path,gate3_path:Path,gate4_path:Path,gate7_path:Path,mesh_path:Path,rest_request_path:Path,request_path:Path)->dict[str,Any]:
 gate4=_evidence(gate4_path,"worldmodel.round646.sparse-global-mechanics-operator-evidence.v1",4,GATE4_EVIDENCE);_evidence(gate7_path,"worldmodel.round646.self-contact-topology-exclusion-evidence.v1",7,GATE7_EVIDENCE)
 try:sparse=compile_sparse_global_mechanics_operator(gate1_path,gate3_path,mesh_path,rest_request_path)
 except (SparseGlobalOperatorError,OSError,ValueError) as exc:raise MeshUncertaintyConvergenceError(str(exc)) from exc
 rest_value=json.loads(rest_request_path.read_text(encoding="utf-8"));assembly=compile_global_tetrahedral_assembly(gate1_path,mesh_path,rest_request_path);assembly["request_sha256"]=hashlib.sha256(canonical(rest_value)).hexdigest();assembly.pop("global_assembly_receipt_id",None);assembly["global_assembly_receipt_id"]=hashlib.sha256(canonical(assembly)).hexdigest();sparse["rest_assembly_receipt_id"]=assembly["global_assembly_receipt_id"];sparse.pop("sparse_operator_receipt_id",None);sparse["sparse_operator_receipt_id"]=hashlib.sha256(canonical(sparse)).hexdigest()
 if sparse["sparse_operator_receipt_id"]!=gate4.get("sparse_operator_receipt_id"):raise MeshUncertaintyConvergenceError("Gate 4 operator lineage differs")
 raw=request_path.read_bytes();request=json.loads(raw);required={"schema","request_id","gate7_evidence_identity","mass_scale_interval","stiffness_scale_interval","horizon_s","step_counts","constrained_dofs","initial_displacement_m","initial_velocity_m_s","integrator","authority"}
 if not isinstance(request,dict) or set(request)!=required or request["schema"]!="worldmodel.mesh-uncertainty-convergence-request.v1" or request["request_id"]!="round646-linearized-midpoint-convergence" or request["gate7_evidence_identity"]!=GATE7_EVIDENCE or request["integrator"]!="implicit_midpoint_linear_elastodynamics" or request["authority"]!=AUTHORITY:raise MeshUncertaintyConvergenceError("convergence request differs")
 mass_interval=_interval(request["mass_scale_interval"],"mass interval");stiffness_interval=_interval(request["stiffness_scale_interval"],"stiffness interval");horizon=_finite(request["horizon_s"],"horizon")
 if horizon<=0:raise MeshUncertaintyConvergenceError("horizon differs")
 steps=request["step_counts"]
 if not isinstance(steps,list) or len(steps)<3 or any(not isinstance(x,int) or isinstance(x,bool) or x<=0 for x in steps) or any(steps[i+1]!=2*steps[i] for i in range(len(steps)-1)):raise MeshUncertaintyConvergenceError("step refinements differ")
 order=sparse["global_dof_order"];constrained=request["constrained_dofs"]
 if not isinstance(constrained,list) or len(constrained)!=6 or len(set(constrained))!=6 or any(x not in order for x in constrained):raise MeshUncertaintyConvergenceError("constrained dofs differ")
 fixed=[order.index(x) for x in constrained];free=[i for i in range(len(order)) if i not in fixed];k0=_dense(sparse["stiffness_csr"])[np.ix_(free,free)];m0=_dense(sparse["consistent_mass_csr"])[np.ix_(free,free)]
 u0=np.zeros(len(free));v0=np.zeros(len(free))
 for values,target,label in ((request["initial_displacement_m"],u0,"initial displacement"),(request["initial_velocity_m_s"],v0,"initial velocity")):
  if not isinstance(values,dict) or any(dof not in order or dof in constrained for dof in values):raise MeshUncertaintyConvergenceError(label+" differs")
  for dof,value in values.items():target[free.index(order.index(dof))]=_finite(value,label)
 if np.linalg.norm(u0)+np.linalg.norm(v0)==0:raise MeshUncertaintyConvergenceError("initial state differs")
 scenarios=[];terminal_norms=[];frequency_extrema=[];nominal_terminal=None
 for mass_scale,stiffness_scale in itertools.product(mass_interval,stiffness_interval):
  m=mass_scale*m0;k=stiffness_scale*k0;ue,ve,omega=_exact(m,k,u0,v0,horizon);runs=[];errors=[]
  for count in steps:
   u,v,energy_res,reversal=_integrate(m,k,u0,v0,horizon,count);error=float(np.sqrt(np.linalg.norm(u-ue)**2+np.linalg.norm(v-ve)**2));errors.append(error);runs.append({"step_count":count,"time_step_s":horizon/count,"state_error":error,"maximum_energy_residual_j":energy_res,"time_reversal_residual":reversal})
  ratios=[errors[i]/errors[i+1] for i in range(len(errors)-1)];orders=[math.log(r,2) for r in ratios];terminal=float(np.linalg.norm(ue));terminal_norms.append(terminal);frequency_extrema.append((float(np.min(omega)),float(np.max(omega))));scenarios.append({"mass_scale":mass_scale,"stiffness_scale":stiffness_scale,"minimum_frequency_rad_s":float(np.min(omega)),"maximum_frequency_rad_s":float(np.max(omega)),"exact_terminal_displacement_norm_m":terminal,"refinement_runs":runs,"error_ratios":ratios,"observed_orders":orders,"minimum_observed_order":min(orders)})
 mn=(mass_interval[0]+mass_interval[1])/2;kn=(stiffness_interval[0]+stiffness_interval[1])/2;un,_,_= _exact(mn*m0,kn*k0,u0,v0,horizon);nominal_terminal=float(np.linalg.norm(un));max_energy=max(run["maximum_energy_residual_j"] for s in scenarios for run in s["refinement_runs"]);max_reversal=max(run["time_reversal_residual"] for s in scenarios for run in s["refinement_runs"]);minimum_order=min(s["minimum_observed_order"] for s in scenarios);max_finest=max(s["refinement_runs"][-1]["state_error"] for s in scenarios);constraint_drift=0.;uncertainty_contains=min(terminal_norms)-1e-15<=nominal_terminal<=max(terminal_norms)+1e-15
 by={(s["mass_scale"],s["stiffness_scale"]):s["maximum_frequency_rad_s"] for s in scenarios};monotonic=all(by[(mass,stiffness_interval[1])]>by[(mass,stiffness_interval[0])] for mass in mass_interval) and all(by[(mass_interval[0],stiff)]>by[(mass_interval[1],stiff)] for stiff in stiffness_interval)
 if np.min(np.linalg.eigvalsh(k0))<=0 or np.min(np.linalg.eigvalsh(m0))<=0 or max_energy>1e-12 or max_reversal>1e-10 or minimum_order<1.8 or max_finest>1e-2 or not uncertainty_contains or not monotonic:raise MeshUncertaintyConvergenceError("uncertainty convergence certificate differs: "+json.dumps({"kmin":float(np.min(np.linalg.eigvalsh(k0))),"mmin":float(np.min(np.linalg.eigvalsh(m0))),"energy":max_energy,"reversal":max_reversal,"order":minimum_order,"finest":max_finest,"contains":uncertainty_contains,"monotonic":monotonic},sort_keys=True))
 out={"schema":"worldmodel.mesh-uncertainty-convergence-receipt.v1","status":"uncertainty_conservation_convergence_verified","gate7_evidence_identity":GATE7_EVIDENCE,"sparse_operator_receipt_id":sparse["sparse_operator_receipt_id"],"request_id":request["request_id"],"request_sha256":hashlib.sha256(raw).hexdigest(),"full_dof_count":len(order),"constrained_dof_count":len(fixed),"free_dof_count":len(free),"constrained_dofs":constrained,"reduced_stiffness_minimum_eigenvalue_n_m":float(np.min(np.linalg.eigvalsh(k0))),"reduced_mass_minimum_eigenvalue_kg":float(np.min(np.linalg.eigvalsh(m0))),"uncertainty_scenario_count":len(scenarios),"integration_run_count":len(scenarios)*len(steps),"scenarios":scenarios,"maximum_energy_conservation_residual_j":max_energy,"maximum_time_reversal_residual":max_reversal,"minimum_observed_convergence_order":minimum_order,"maximum_finest_state_error":max_finest,"terminal_displacement_norm_interval_m":[min(terminal_norms),max(terminal_norms)],"nominal_terminal_displacement_norm_m":nominal_terminal,"nominal_contained_by_corner_interval":uncertainty_contains,"frequency_interval_monotonicity_verified":monotonic,"maximum_constraint_drift":constraint_drift,"all_uncertainty_corners_verified":True,"energy_conservation_verified":True,"second_order_convergence_verified":True,"time_reversibility_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"simulation_steps_computed":len(scenarios)*sum(steps),"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["uncertainty_convergence_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
