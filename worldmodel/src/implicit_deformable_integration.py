from __future__ import annotations
import copy,hashlib,json,math,tempfile
from pathlib import Path
from typing import Any
import numpy as np
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.tetrahedral_internal_force_tangent import TetrahedralForceTangentError,compile_tetrahedral_internal_force_tangent

GATE4_EVIDENCE="c83f487a1aee7ffe553d2bbba1f596e8e72fedebf8f081165ccd90fe0d9d2b5b"

class ImplicitDeformableIntegrationError(ValueError):pass

def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round645.tetrahedral-internal-force-tangent-evidence.v1" or value.get("gate")!=4 or value.get("status")!="pass" or stored!=GATE4_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise ImplicitDeformableIntegrationError("Gate 4 evidence differs")
 return value

def compile_implicit_deformable_step(gate1_path:Path,gate2_path:Path,gate3_path:Path,gate4_path:Path,state_path:Path,time_step_s:float,max_iterations:int=30)->dict[str,Any]:
 _evidence(gate4_path)
 if not isinstance(time_step_s,(int,float)) or isinstance(time_step_s,bool) or not math.isfinite(time_step_s) or time_step_s<=0 or time_step_s>1.:raise ImplicitDeformableIntegrationError("time step differs")
 if not isinstance(max_iterations,int) or isinstance(max_iterations,bool) or max_iterations<1 or max_iterations>100:raise ImplicitDeformableIntegrationError("iteration limit differs")
 state=json.loads(state_path.read_text(encoding="utf-8"));node_ids=[n["node_id"] for n in state["nodes"]];fixed=set(state["boundary_conditions"]);free=np.asarray([3*a+i for a,n in enumerate(node_ids) if n not in fixed for i in range(3)],dtype=int)
 if free.size==0:raise ImplicitDeformableIntegrationError("no free degrees of freedom")
 x0=np.asarray([n["position_m"] for n in state["nodes"]],dtype=np.float64).reshape(-1);v0=np.asarray([n["velocity_m_s"] for n in state["nodes"]],dtype=np.float64).reshape(-1);m=np.repeat(np.asarray([n["mass_kg"] for n in state["nodes"]],dtype=np.float64),3);external=np.zeros(12)
 for item in state["external_forces"]:external[3*node_ids.index(item["node_id"]):3*node_ids.index(item["node_id"])+3]=item["force_n"]
 y=x0+time_step_s*v0;y[[i for i in range(12) if i not in set(free.tolist())]]=x0[[i for i in range(12) if i not in set(free.tolist())]]
 with tempfile.TemporaryDirectory(prefix="wm645-implicit-") as temporary:
  trial_path=Path(temporary)/"trial.json"
  def evaluate(x:np.ndarray):
   trial=copy.deepcopy(state)
   for a,n in enumerate(trial["nodes"]):n["position_m"]=[float(z) for z in x[3*a:3*a+3]]
   trial_path.write_bytes(canonical(trial))
   receipt=compile_tetrahedral_internal_force_tangent(gate1_path,gate2_path,gate3_path,trial_path);gradient=np.asarray(receipt["potential_energy_gradient_n"],dtype=np.float64).reshape(-1);tangent=np.asarray(receipt["consistent_energy_hessian_n_m"],dtype=np.float64);delta=x-y
   objective=.5*float(np.sum(m[free]*delta[free]**2))/(time_step_s*time_step_s)+float(receipt["element_energy_j"])-float(external@x)
   residual=m[free]*delta[free]/(time_step_s*time_step_s)+gradient[free]-external[free];hessian=np.diag(m[free]/(time_step_s*time_step_s))+tangent[np.ix_(free,free)]
   return objective,residual,hessian,receipt
  x=x0.copy()
  try:initial_objective,initial_residual,_,initial_receipt=evaluate(x)
  except (TetrahedralForceTangentError,OSError,ValueError) as exc:raise ImplicitDeformableIntegrationError(str(exc)) from exc
  initial_norm=float(np.linalg.norm(initial_residual));target=max(1e-6,1e-10*max(1.,initial_norm));history=[];converged=False;accepted_steps=0
  for iteration in range(max_iterations):
   try:objective,residual,hessian,receipt=evaluate(x)
   except (TetrahedralForceTangentError,OSError,ValueError) as exc:raise ImplicitDeformableIntegrationError(str(exc)) from exc
   norm=float(np.linalg.norm(residual));history.append({"iteration":iteration,"incremental_objective_j":objective,"residual_norm_n":norm})
   if norm<=target:converged=True;break
   try:direction=np.linalg.solve(hessian,-residual)
   except np.linalg.LinAlgError as exc:raise ImplicitDeformableIntegrationError("implicit Hessian is singular") from exc
   directional=float(residual@direction)
   if not math.isfinite(directional) or directional>=0:direction=-residual/max(1.,float(np.linalg.norm(residual)));directional=float(residual@direction)
   alpha=1.;accepted=False
   for _ in range(40):
    candidate=x.copy();candidate[free]+=alpha*direction
    try:candidate_objective,_,_,_=evaluate(candidate)
    except (TetrahedralForceTangentError,OSError,ValueError):candidate_objective=math.inf
    if math.isfinite(candidate_objective) and candidate_objective<=objective+1e-4*alpha*directional:x=candidate;accepted=True;accepted_steps+=1;break
    alpha*=.5
   if not accepted:raise ImplicitDeformableIntegrationError("line search did not find an admissible step")
  if not converged:
   final_objective,final_residual,_,final_receipt=evaluate(x);final_norm=float(np.linalg.norm(final_residual))
   if final_norm<=target:converged=True;history.append({"iteration":max_iterations,"incremental_objective_j":final_objective,"residual_norm_n":final_norm})
  if not converged:raise ImplicitDeformableIntegrationError(f"implicit solve did not converge: residual {final_norm} exceeds {target}")
  final_objective,final_residual,_,final_receipt=evaluate(x);final_norm=float(np.linalg.norm(final_residual))
 velocity=(x-x0)/time_step_s;velocity[[i for i in range(12) if i not in set(free.tolist())]]=0.
 next_state=copy.deepcopy(state);next_state["time"]={"tick":int(state["time"]["tick"])+1,"seconds":float(state["time"]["seconds"])+float(time_step_s)}
 for a,n in enumerate(next_state["nodes"]):n["position_m"]=[float(z) for z in x[3*a:3*a+3]];n["velocity_m_s"]=[float(z) for z in velocity[3*a:3*a+3]]
 initial_kinetic=.5*float(np.sum(m[free]*v0[free]**2));final_kinetic=.5*float(np.sum(m[free]*velocity[free]**2));initial_mechanical=initial_kinetic+float(initial_receipt["element_energy_j"])-float(external@x0);final_mechanical=final_kinetic+float(final_receipt["element_energy_j"])-float(external@x);dissipation=initial_mechanical-final_mechanical
 scale=max(1.,abs(initial_mechanical),abs(final_mechanical))
 if final_objective>initial_objective+1e-9*max(1.,abs(initial_objective)) or dissipation < -1e-8*scale or final_norm>target:raise ImplicitDeformableIntegrationError("energy or convergence certificate differs")
 reference=np.asarray([n["reference_position_m"] for n in state["nodes"]],dtype=np.float64);dm=np.column_stack((reference[1]-reference[0],reference[2]-reference[0],reference[3]-reference[0]));current=x.reshape(4,3);ds=np.column_stack((current[1]-current[0],current[2]-current[0],current[3]-current[0]));final_j=float(np.linalg.det(ds@np.linalg.inv(dm)))
 out={"schema":"worldmodel.implicit-deformable-step-receipt.v1","status":"energy_stable_implicit_step_verified","gate4_evidence_identity":GATE4_EVIDENCE,"initial_force_tangent_receipt_id":initial_receipt["force_tangent_receipt_id"],"final_force_tangent_receipt_id":final_receipt["force_tangent_receipt_id"],"state_id":state["state_id"],"integrator":"backward_euler_incremental_potential_newton","time_step_s":float(time_step_s),"free_dof_count":int(free.size),"fixed_dof_count":int(12-free.size),"iterations":len(history)-1 if history and history[-1]["residual_norm_n"]<=target else len(history),"accepted_newton_steps":accepted_steps,"convergence_target_n":target,"initial_residual_norm_n":initial_norm,"final_residual_norm_n":final_norm,"incremental_objective_initial_j":initial_objective,"incremental_objective_final_j":final_objective,"initial_kinetic_energy_j":initial_kinetic,"final_kinetic_energy_j":final_kinetic,"initial_elastic_energy_j":float(initial_receipt["element_energy_j"]),"final_elastic_energy_j":float(final_receipt["element_energy_j"]),"initial_mechanical_energy_j":initial_mechanical,"final_mechanical_energy_j":final_mechanical,"numerical_dissipation_j":dissipation,"final_jacobian_determinant":final_j,"convergence_history":history,"next_state":next_state,"simulation_step_computed":True,"repository_fixture_only":True,"authority":AUTHORITY,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 out["implicit_step_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
