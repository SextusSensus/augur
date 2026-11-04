from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical,_volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle,_norm,_sub
from src.monolithic_nonlocal_coulomb_impulse import _golden,compile_monolithic_nonlocal_coulomb
GATE5=("worldmodel.round647.monolithic-nonlocal-coulomb-impulse-evidence.v1","1b77f37b4939fcf950cf36557c171d0419d6bfe8f0eec57ea9fca5710a2e702c","9a4acde44367062f7f78bd719678360eff3e1ff27ad831679d44224a5294535d")
class CoupledImplicitTransitionError(ValueError):pass
def _assemble(reference:dict[str,np.ndarray],current:dict[str,np.ndarray],elements:list[dict[str,Any]],young:float,nu:float,order:list[str]):
 dof=3*len(order);index={n:i for i,n in enumerate(order)};gradient=np.zeros(dof);tangent=np.zeros((dof,dof));energy=0.;volumes={};mu=young/(2*(1+nu));lam=young*nu/((1+nu)*(1-2*nu))
 for element in elements:
  ids=element["node_ids"];x=np.asarray([reference[n] for n in ids]);y=np.asarray([current[n] for n in ids]);dm=np.column_stack((x[1]-x[0],x[2]-x[0],x[3]-x[0]));inv_dm=np.linalg.inv(dm);volume=float(np.linalg.det(dm))/6;ds=np.column_stack((y[1]-y[0],y[2]-y[0],y[3]-y[0]));f=ds@inv_dm;j=float(np.linalg.det(f))
  if volume<=1e-12 or j<=1e-8 or not math.isfinite(j):raise CoupledImplicitTransitionError("element inversion differs")
  volumes[element["element_id"]]=volume*j;logj=math.log(j);finvt=np.linalg.inv(f).T;p=mu*(f-finvt)+lam*logj*finvt;psi=.5*mu*(float(np.sum(f*f))-3)-mu*logj+.5*lam*logj*logj;shape=np.vstack((-np.sum(inv_dm,axis=0),inv_dm));local_gradient=np.asarray([volume*(p@g) for g in shape]);local_tangent=np.zeros((12,12))
  for a in range(4):
   for b in range(4):
    for i in range(3):
     for k in range(3):
      total=0.
      for q in range(3):
       for ell in range(3):total+=shape[a,q]*(mu*(1. if i==k and q==ell else 0.)+lam*finvt[i,q]*finvt[k,ell]+(mu-lam*logj)*finvt[i,ell]*finvt[k,q])*shape[b,ell]
      local_tangent[3*a+i,3*b+k]=volume*total
  ids_dof=[3*index[n]+axis for n in ids for axis in range(3)]
  for a,ga in enumerate(ids_dof):
   gradient[ga]+=local_gradient.reshape(-1)[a]
   for b,gb in enumerate(ids_dof):tangent[ga,gb]+=local_tangent[a,b]
  energy+=volume*psi
 if np.linalg.norm(tangent-tangent.T,np.inf)>1e-8*max(1.,np.linalg.norm(tangent,np.inf)) or np.linalg.norm(gradient.reshape(-1,3).sum(axis=0))>1e-8*max(1.,np.linalg.norm(gradient)):raise CoupledImplicitTransitionError("assembly conservation differs")
 return energy,gradient,tangent,volumes
def compile_coupled_implicit_transition(gate2_path:Path,gate3_path:Path,gate4_path:Path,gate5_path:Path,mesh_path:Path,sweep_path:Path,jacobian_query_path:Path,coulomb_query_path:Path,transition_query_path:Path)->dict[str,Any]:
 evidence=json.loads(gate5_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
 if evidence.get("schema")!=GATE5[0] or evidence.get("status")!="pass" or stored!=GATE5[1] or evidence.get("monolithic_coulomb_receipt_id")!=GATE5[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise CoupledImplicitTransitionError("Gate 5 evidence differs")
 try:gate5=compile_monolithic_nonlocal_coulomb(gate2_path,gate3_path,gate4_path,mesh_path,sweep_path,jacobian_query_path,coulomb_query_path)
 except (OSError,ValueError) as exc:raise CoupledImplicitTransitionError(str(exc)) from exc
 if gate5["monolithic_coulomb_receipt_id"]!=GATE5[2]:raise CoupledImplicitTransitionError("Gate 5 receipt differs")
 query=json.loads(transition_query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate5_evidence_identity","gate5_receipt_id","time_step_s","material","integrator","expected_contact_regime","authority"};material=query.get("material") if isinstance(query,dict) else None
 if not isinstance(query,dict) or set(query)!=fields or query["schema"]!="worldmodel.coupled-implicit-nonlocal-contact-transition-query.v1" or query["query_id"]!="round647-coupled-implicit-transition" or query["gate5_evidence_identity"]!=GATE5[1] or query["gate5_receipt_id"]!=GATE5[2] or query["integrator"]!="backward_euler_consistent_tangent_monolithic_contact" or query["expected_contact_regime"] not in {"sticking","sliding"} or query["authority"]!=AUTHORITY:raise CoupledImplicitTransitionError("transition query differs")
 dt=query["time_step_s"]
 if not isinstance(dt,(int,float)) or isinstance(dt,bool) or not math.isfinite(dt) or dt<=0 or dt>.001 or not isinstance(material,dict) or set(material)!={"model","young_modulus_pa","poisson_ratio"} or material["model"]!="compressible_isotropic_neo_hookean":raise CoupledImplicitTransitionError("integration or material differs")
 young=material["young_modulus_pa"];nu=material["poisson_ratio"]
 if not isinstance(young,(int,float)) or isinstance(young,bool) or not math.isfinite(young) or young<=0 or young>1e6 or not isinstance(nu,(int,float)) or isinstance(nu,bool) or not math.isfinite(nu) or not 0<nu<.49:raise CoupledImplicitTransitionError("material parameter differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));sweep=json.loads(sweep_path.read_text(encoding="utf-8"));jacobian_query=json.loads(jacobian_query_path.read_text(encoding="utf-8"));order=gate5["node_order"];alpha=evidence.get("impact_time_s",json.loads(gate4_path.read_text())["impact_time_s"])/sweep["duration_s"];position={n:np.asarray([sweep["start_position_m"][n][i]+alpha*(sweep["end_position_m"][n][i]-sweep["start_position_m"][n][i]) for i in range(3)]) for n in order};reference={n["node_id"]:np.asarray(n["reference_position_m"],dtype=float) for n in mesh["nodes"]};v_pre=np.asarray([x for n in order for x in jacobian_query["nodal_velocity_m_s"][n]],dtype=float);masses=np.repeat([next(float(x["mass_kg"]) for x in mesh["nodes"] if x["node_id"]==n) for n in order],3);M=np.diag(masses);energy0,g,K,volumes0=_assemble(reference,position,mesh["elements"],float(young),float(nu),order);H=M+dt*dt*K
 if np.min(np.linalg.eigvalsh(.5*(H+H.T)))<=0:raise CoupledImplicitTransitionError("implicit metric differs")
 b=M@v_pre-dt*g;Hinv=np.linalg.inv(H);A=np.zeros((6,21))
 for group,node in enumerate(["n5","n6"]):
  for axis in range(3):A[3*group+axis,3*order.index(node)+axis]=1;A[3*group+axis,3*order.index("n4")+axis]=-1
 S=A@Hinv@A.T;Sinv=np.linalg.inv(S);v_free=Hinv@b;v_eq=v_free-Hinv@A.T@Sinv@A@v_free;P=Hinv-Hinv@A.T@Sinv@A@Hinv
 from src.nonlocal_contact_frame_jacobian import compile_nonlocal_contact_jacobian
 kin=compile_nonlocal_contact_jacobian(gate2_path,gate3_path,mesh_path,sweep_path,jacobian_query_path);J=np.asarray(kin["contact_jacobian"],dtype=float);W=J@P@J.T;u=J@v_eq;mu=float(json.loads(coulomb_query_path.read_text())["friction_law"]["coefficient"]);sticking=-np.linalg.solve(W,u);sticking_feasible=sticking[0]>=0 and np.linalg.norm(sticking[1:])<=mu*sticking[0]+1e-12
 if sticking_feasible:lam=sticking;regime="sticking";search_gap=0.
 else:
  def candidate(theta):
   direction=np.array([math.cos(theta),math.sin(theta)]);denominator=W[0,0]+mu*(W[0,1:]@direction)
   if denominator<=1e-14:return None
   normal=-u[0]/denominator
   if normal<=0:return None
   value=np.r_[normal,mu*normal*direction];return float(u@value+.5*value@W@value),value
  grid=[(candidate(-math.pi+2*math.pi*i/4096)[0],-math.pi+2*math.pi*i/4096) for i in range(4096) if candidate(-math.pi+2*math.pi*i/4096) is not None];coarse=min(grid);theta,_=_golden(lambda x:candidate(x)[0] if candidate(x) is not None else math.inf,coarse[1]);lam=candidate(theta)[1];regime="sliding";dense=min(candidate(-math.pi+2*math.pi*i/131072)[0] for i in range(131072));search_gap=abs(candidate(theta)[0]-dense)
 if regime!=query["expected_contact_regime"]:raise CoupledImplicitTransitionError("contact regime differs")
 gamma=-Sinv@A@Hinv@(b+J.T@lam);v=Hinv@(b+A.T@gamma+J.T@lam);u_post=J@v;residual=H@v-b-A.T@gamma-J.T@lam;equality_residual=float(np.linalg.norm(A@v,np.inf));stationarity=float(np.linalg.norm(residual,np.inf));position1={n:position[n]+dt*v[3*i:3*i+3] for i,n in enumerate(order)};energy1,g1,K1,volumes1=_assemble(reference,position1,mesh["elements"],float(young),float(nu),order);kinetic0=.5*float(v_pre@M@v_pre);kinetic1=.5*float(v@M@v);mechanical_change=kinetic1+energy1-kinetic0-energy0;face=kin["pair"]["face_node_ids"];vertex=kin["pair"]["vertex_node_id"];witness1,bary1,region1=closest_point_triangle(position1[vertex].tolist(),*[position1[n].tolist() for n in face]);gap1=_norm(_sub(position1[vertex].tolist(),witness1))-float(sweep["contact_thickness_m"]);momentum_change=np.array([sum(masses[3*i+a]*(v[3*i+a]-v_pre[3*i+a]) for i in range(len(order))) for a in range(3)]);velocity_difference=float(np.linalg.norm(v-np.asarray([x for n in order for x in gate5["post_nodal_velocity_m_s"][n]])));friction_work=float(lam[1:]@u_post[1:])
 receipt={"schema":"worldmodel.coupled-implicit-nonlocal-contact-transition.v1","status":"coupled_implicit_transition_verified","gate5_evidence_identity":stored,"gate5_receipt_id":GATE5[2],"query_id":query["query_id"],"integrator":query["integrator"],"time_step_s":float(dt),"material":material,"node_order":order,"initial_elastic_energy_j":energy0,"final_elastic_energy_j":energy1,"initial_internal_force_norm_n":float(np.linalg.norm(g)),"implicit_metric_minimum_eigenvalue":float(np.min(np.linalg.eigvalsh(.5*(H+H.T)))),"contact_effective_mass_inverse":W.tolist(),"free_contact_velocity_frame_m_s":u.tolist(),"contact_regime":regime,"contact_impulse_frame_n_s":lam.tolist(),"post_contact_velocity_frame_m_s":u_post.tolist(),"equality_impulse_multipliers_n_s":gamma.tolist(),"next_position_m":{n:position1[n].tolist() for n in order},"next_velocity_m_s":{n:v[3*i:3*i+3].tolist() for i,n in enumerate(order)},"initial_current_element_volume_m3":volumes0,"next_current_element_volume_m3":volumes1,"minimum_next_element_volume_m3":min(volumes1.values()),"next_contact_feature_region":region1,"next_contact_barycentric_coordinates":bary1,"next_contact_gap_m":gap1,"equality_residual_m_s":equality_residual,"stationarity_residual_n_s":stationarity,"normal_complementarity_residual_n_m":abs(float(lam[0]*u_post[0])),"coulomb_cone_residual_n_s":abs(float(np.linalg.norm(lam[1:])-mu*lam[0])) if regime=="sliding" else max(0.,float(np.linalg.norm(lam[1:])-mu*lam[0])),"frictional_work_j":friction_work,"initial_mechanical_energy_j":kinetic0+energy0,"final_mechanical_energy_j":kinetic1+energy1,"mechanical_energy_change_j":mechanical_change,"linear_momentum_change_kg_m_s":momentum_change.tolist(),"velocity_difference_from_impulse_only_m_s":velocity_difference,"sliding_search_objective_gap":search_gap,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["coupled_implicit_transition_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
