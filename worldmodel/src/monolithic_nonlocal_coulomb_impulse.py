from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.nonlocal_contact_frame_jacobian import compile_nonlocal_contact_jacobian
GATE4=("worldmodel.round647.nonlocal-contact-frame-jacobian-evidence.v1","df27a167443dc916b67801e7d97030d6f957f120dda0b45859e3c706ecb2db6a","a429133288993ac10eda212be24fe58a0aee21f2a4419778a6c4a24c277c6bc0")
class MonolithicCoulombImpulseError(ValueError):pass
def _golden(objective,center,half_width=2*math.pi/4096,iterations=96):
 a=center-half_width;b=center+half_width;ratio=(math.sqrt(5)-1)/2;c=b-ratio*(b-a);d=a+ratio*(b-a);fc=objective(c);fd=objective(d)
 for _ in range(iterations):
  if fc<=fd:b=d;d=c;fd=fc;c=b-ratio*(b-a);fc=objective(c)
  else:a=c;c=d;fc=fd;d=a+ratio*(b-a);fd=objective(d)
 x=(a+b)/2;return x,objective(x)
def compile_monolithic_nonlocal_coulomb(gate2_path:Path,gate3_path:Path,gate4_path:Path,mesh_path:Path,sweep_path:Path,jacobian_query_path:Path,solve_query_path:Path)->dict[str,Any]:
 evidence=json.loads(gate4_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
 if evidence.get("schema")!=GATE4[0] or evidence.get("status")!="pass" or stored!=GATE4[1] or evidence.get("contact_jacobian_receipt_id")!=GATE4[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise MonolithicCoulombImpulseError("Gate 4 evidence differs")
 try:kinematics=compile_nonlocal_contact_jacobian(gate2_path,gate3_path,mesh_path,sweep_path,jacobian_query_path)
 except (OSError,ValueError) as exc:raise MonolithicCoulombImpulseError(str(exc)) from exc
 if kinematics["contact_jacobian_receipt_id"]!=GATE4[2]:raise MonolithicCoulombImpulseError("Gate 4 receipt differs")
 query=json.loads(solve_query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate4_evidence_identity","gate4_receipt_id","equality_constraints","normal_impact_law","friction_law","expected_regime","authority"}
 equality={"kind":"terminal_face_rigid_translation","anchor_node_id":"n4","tied_node_ids":["n5","n6"],"axes":["x","y","z"]};normal_law={"restitution":0.0,"active_contact_required":True}
 if not isinstance(query,dict) or set(query)!=fields or query["schema"]!="worldmodel.monolithic-nonlocal-coulomb-impulse-query.v1" or query["query_id"]!="round647-monolithic-nonlocal-coulomb" or query["gate4_evidence_identity"]!=GATE4[1] or query["gate4_receipt_id"]!=GATE4[2] or query["equality_constraints"]!=equality or query["normal_impact_law"]!=normal_law or query["expected_regime"] not in {"sticking","sliding"} or query["authority"]!=AUTHORITY:raise MonolithicCoulombImpulseError("solve query differs")
 friction=query["friction_law"]
 if not isinstance(friction,dict) or set(friction)!={"kind","coefficient"} or friction["kind"]!="coulomb_disk_maximum_dissipation" or not isinstance(friction["coefficient"],(int,float)) or isinstance(friction["coefficient"],bool) or not math.isfinite(friction["coefficient"]) or not 0<=friction["coefficient"]<=1:raise MonolithicCoulombImpulseError("friction differs")
 mu=float(friction["coefficient"]);mesh=json.loads(mesh_path.read_text(encoding="utf-8"));velocity_query=json.loads(jacobian_query_path.read_text(encoding="utf-8"));order=kinematics["node_order"];dof=3*len(order);masses=np.repeat([next(float(x["mass_kg"]) for x in mesh["nodes"] if x["node_id"]==node) for node in order],3);mass=np.diag(masses);mass_inverse=np.diag(1/masses);v_pre=np.array([x for node in order for x in velocity_query["nodal_velocity_m_s"][node]],dtype=float);J=np.array(kinematics["contact_jacobian"],dtype=float)
 A=np.zeros((6,dof))
 for group,node in enumerate(["n5","n6"]):
  for axis in range(3):A[3*group+axis,3*order.index(node)+axis]=1;A[3*group+axis,3*order.index("n4")+axis]=-1
 equality_mass=A@mass_inverse@A.T
 try:equality_inverse=np.linalg.inv(equality_mass)
 except np.linalg.LinAlgError as exc:raise MonolithicCoulombImpulseError("equality rank differs") from exc
 equality_pre=A@v_pre
 if np.linalg.norm(equality_pre,np.inf)>1e-12:raise MonolithicCoulombImpulseError("preimpact equality differs")
 projected_inverse=mass_inverse-mass_inverse@A.T@equality_inverse@A@mass_inverse;W=J@projected_inverse@J.T;u=J@v_pre
 if np.min(np.linalg.eigvalsh(W))<=0 or u[0]>=0:raise MonolithicCoulombImpulseError("effective contact problem differs")
 sticking=-np.linalg.solve(W,u);sticking_feasible=sticking[0]>=0 and np.linalg.norm(sticking[1:])<=mu*sticking[0]+1e-12
 if sticking_feasible:lam=sticking;regime="sticking";search_gap=0.
 else:
  def candidate(theta):
   direction=np.array([math.cos(theta),math.sin(theta)]);denominator=W[0,0]+mu*(W[0,1:]@direction)
   if denominator<=1e-14:return None
   normal=-u[0]/denominator
   if normal<=0:return None
   value=np.r_[normal,mu*normal*direction];objective=float(u@value+.5*value@W@value);return objective,value
  grid=[]
  for i in range(4096):
   theta=-math.pi+2*math.pi*i/4096;item=candidate(theta)
   if item is not None:grid.append((item[0],theta,item[1]))
  if not grid:raise MonolithicCoulombImpulseError("friction solve has no feasible candidate")
  coarse=min(grid,key=lambda x:(x[0],x[1]));theta,objective=_golden(lambda x:candidate(x)[0] if candidate(x) is not None else math.inf,coarse[1]);final=candidate(theta)
  if final is None:raise MonolithicCoulombImpulseError("friction solve differs")
  lam=final[1];regime="sliding";dense=min(candidate(-math.pi+2*math.pi*i/65536)[0] for i in range(65536));search_gap=abs(float(final[0]-dense))
 if regime!=query["expected_regime"]:raise MonolithicCoulombImpulseError("expected regime differs")
 gamma=-equality_inverse@A@mass_inverse@J.T@lam;v_post=v_pre+mass_inverse@(A.T@gamma+J.T@lam);u_post=J@v_post;equality_residual=float(np.linalg.norm(A@v_post,np.inf));stationarity=float(np.linalg.norm(mass@(v_post-v_pre)-A.T@gamma-J.T@lam,np.inf));normal_complementarity=abs(float(lam[0]*u_post[0]));cone_residual=abs(float(np.linalg.norm(lam[1:])-mu*lam[0])) if regime=="sliding" else max(0.,float(np.linalg.norm(lam[1:])-mu*lam[0]));slip=np.linalg.norm(u_post[1:]);tangent_impulse_norm=np.linalg.norm(lam[1:]);dissipation_alignment=float(np.linalg.norm(lam[1:]/tangent_impulse_norm+u_post[1:]/slip)) if regime=="sliding" and slip>0 and tangent_impulse_norm>0 else 0.;friction_work=float(lam[1:]@u_post[1:]);energy_change=float(.5*v_post@mass@v_post-.5*v_pre@mass@v_pre);momentum_change=np.array([sum(masses[3*i+a]*(v_post[3*i+a]-v_pre[3*i+a]) for i in range(len(order))) for a in range(3)]);W_no_equality=J@mass_inverse@J.T
 receipt={"schema":"worldmodel.monolithic-nonlocal-coulomb-impulse.v1","status":"monolithic_coulomb_impulse_verified","gate4_evidence_identity":stored,"gate4_receipt_id":GATE4[2],"query_id":query["query_id"],"node_order":order,"equality_row_count":6,"contact_effective_mass_inverse":W.tolist(),"contact_effective_mass_inverse_without_equalities":W_no_equality.tolist(),"pre_relative_velocity_frame_m_s":u.tolist(),"contact_impulse_frame_n_s":lam.tolist(),"normal_impulse_n_s":float(lam[0]),"tangential_impulse_norm_n_s":float(np.linalg.norm(lam[1:])),"friction_coefficient":mu,"regime":regime,"post_relative_velocity_frame_m_s":u_post.tolist(),"post_nodal_velocity_m_s":{node:v_post[3*i:3*i+3].tolist() for i,node in enumerate(order)},"equality_impulse_multipliers_n_s":gamma.tolist(),"equality_residual_m_s":equality_residual,"stationarity_residual_n_s":stationarity,"normal_complementarity_residual_n_m":normal_complementarity,"coulomb_cone_residual_n_s":cone_residual,"maximum_dissipation_alignment_residual":dissipation_alignment,"frictional_work_j":friction_work,"kinetic_energy_change_j":energy_change,"linear_momentum_change_kg_m_s":momentum_change.tolist(),"sliding_search_objective_gap":search_gap,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["monolithic_coulomb_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
