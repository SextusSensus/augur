from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from scipy.optimize import minimize, root
from src.multibody_coupled_delassus import compile_multibody_coupled_delassus
from src.multibody_contact_frame_jacobian import compile_multibody_contact_jacobian
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
GATE5="1ef53fe3036d4c641b1d7b0caf52d10c8f6a698b50995cbf2f18acbb348b4310";CONTACTS=("environment:sphere--moving-ceiling","interbody:sphere--chain-face")
class MultibodyMonolithicCoulombError(ValueError):pass
def _golden(fn,center,width,count):
 a=center-width;b=center+width;r=(math.sqrt(5)-1)/2;c=b-r*(b-a);d=a+r*(b-a);fc=fn(c);fd=fn(d)
 for _ in range(count):
  if fc<=fd:b=d;d=c;fd=fc;c=b-r*(b-a);fc=fn(c)
  else:a=c;c=d;fc=fd;d=a+r*(b-a);fd=fn(d)
 x=(a+b)/2;return x,fn(x)
def _evidence(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text(encoding="utf-8"));u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round649.multibody-coupled-delassus-evidence.v1" or v.get("round")!=649 or v.get("gate")!=5 or v.get("status")!="pass" or stored!=GATE5 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise MultibodyMonolithicCoulombError("Gate 5 evidence differs")
 return v
def compile_multibody_monolithic_coulomb(gate5_path:Path,gate4_path:Path,gate3_path:Path,gate2_path:Path,gate1_path:Path,predecessor_path:Path,mesh_path:Path,scene_path:Path,candidate_query_path:Path,event_query_path:Path,jacobian_query_path:Path,delassus_query_path:Path,response_query_path:Path)->dict[str,Any]:
 ev=_evidence(gate5_path);op=compile_multibody_coupled_delassus(gate4_path,gate3_path,gate2_path,gate1_path,predecessor_path,mesh_path,scene_path,candidate_query_path,event_query_path,jacobian_query_path,delassus_query_path)
 if op["multibody_delassus_receipt_id"]!=ev["multibody_delassus_receipt_id"]:raise MultibodyMonolithicCoulombError("Gate 5 receipt differs")
 q=json.loads(response_query_path.read_text(encoding="utf-8"));expected={"schema":"worldmodel.multibody-monolithic-coulomb-response-query.v1","query_id":"round649-two-contact-rigid-angular-coulomb","gate_5_evidence_identity":GATE5,"normal_impact_law":{"restitution":0.,"both_contacts_active_required":True},"friction_coefficients":{CONTACTS[0]:.3,CONTACTS[1]:.4},"friction_law":"coulomb_disk_maximum_dissipation","expected_regimes":{CONTACTS[0]:"sliding",CONTACTS[1]:"sliding"},"angular_grid_count":128,"angular_refinement_iterations":80,"maximum_normal_complementarity_residual_n_m":1e-9,"maximum_coulomb_residual_n_s":1e-9,"maximum_sticking_speed_m_s":1e-9,"maximum_sliding_alignment_residual":1e-5,"authority":AUTHORITY}
 if q!=expected:raise MultibodyMonolithicCoulombError("response query differs")
 kin=compile_multibody_contact_jacobian(gate3_path,gate2_path,gate1_path,predecessor_path,mesh_path,scene_path,candidate_query_path,event_query_path,jacobian_query_path);W=np.array(op["delassus_operator"]);H=np.array(op["effective_metric"]);Hinv=np.linalg.inv(H);J=np.array(kin["stacked_jacobian"]);u=np.array(kin["matrix_contact_velocity_m_s"]);mus=(.3,.4)
 if u[0]>=0 or u[3]>=0:raise MultibodyMonolithicCoulombError("closing velocity differs")
 def candidate(regime,angles):
  columns=sum(3 if x=="sticking" else 1 for x in regime);B=np.zeros((6,columns));rows=[];col=0
  for c,state in enumerate(regime):
   base=3*c
   if state=="sticking":B[base:base+3,col:col+3]=np.eye(3);rows.extend((base,base+1,base+2));col+=3
   else:theta=angles[c];B[base:base+3,col]=[1,mus[c]*math.cos(theta),mus[c]*math.sin(theta)];rows.append(base);col+=1
  try:x=np.linalg.solve(W[np.array(rows),:]@B,-u[np.array(rows)])
  except np.linalg.LinAlgError:return None
  p=B@x;post=u+W@p
  for c,state in enumerate(regime):
   block=p[3*c:3*c+3]
   if block[0]<=0 or np.linalg.norm(block[1:])>mus[c]*block[0]+1e-9:return None
   if state=="sliding" and np.linalg.norm(post[3*c+1:3*c+3])<=1e-10:return None
  return float(u@p+.5*p@W@p),p,post
 regimes=(("sticking","sticking"),("sticking","sliding"),("sliding","sticking"),("sliding","sliding"));grid=q["angular_grid_count"];width=2*math.pi/grid;solutions=[]
 for regime in regimes:
  sliding=[i for i,x in enumerate(regime) if x=="sliding"]
  if not sliding:item=candidate(regime,{})
  elif len(sliding)==1:
   c=sliding[0];trials=[(candidate(regime,{c:-math.pi+2*math.pi*i/grid}),-math.pi+2*math.pi*i/grid) for i in range(grid)];valid=[x for x in trials if x[0] is not None]
   if not valid:item=None
   else:center=min(valid,key=lambda x:x[0][0])[1];theta,_=_golden(lambda z:math.inf if candidate(regime,{c:z}) is None else candidate(regime,{c:z})[0],center,width,q["angular_refinement_iterations"]);item=candidate(regime,{c:theta})
  else:
   best=None
   for i in range(grid):
    a=-math.pi+2*math.pi*i/grid
    for j in range(grid):
     b=-math.pi+2*math.pi*j/grid;trial=candidate(regime,{0:a,1:b})
     if trial is not None and (best is None or trial[0]<best[0]):best=(trial[0],a,b)
   if best is None:item=None
   else:
    def joint_objective(angles):
     trial=candidate(regime,{0:float(angles[0]),1:float(angles[1])})
     return 1e100 if trial is None else trial[0]
    refined=minimize(joint_objective,np.array(best[1:]),method="Nelder-Mead",options={"maxiter":q["angular_refinement_iterations"]*20,"xatol":1e-13,"fatol":1e-13})
    def direction_stationarity(angles):
     trial=candidate(regime,{0:float(angles[0]),1:float(angles[1])})
     if trial is None:return np.array([1e6,1e6])
     post=trial[2];return np.array([-math.sin(angles[c])*post[3*c+1]+math.cos(angles[c])*post[3*c+2] for c in range(2)])
    stationary=root(direction_stationarity,refined.x,tol=1e-12)
    item=candidate(regime,{0:float(stationary.x[0]),1:float(stationary.x[1])})
  if item is not None:solutions.append((item[0],regime,item[1],item[2]))
 if not solutions:raise MultibodyMonolithicCoulombError("no feasible active set")
 objective,regime,p,post=min(solutions,key=lambda x:(x[0],x[1]));wanted=tuple(q["expected_regimes"][x] for x in CONTACTS)
 if regime!=wanted:raise MultibodyMonolithicCoulombError(f"active regime differs: {regime}")
 generalized=J.T@p;delta=Hinv@generalized;normal=max(abs(float(p[i]*post[i])) for i in (0,3));cone=0.;alignment=[];works=[];stick_speed=0.
 for c,state in enumerate(regime):
  block=p[3*c:3*c+3];slip=post[3*c+1:3*c+3];cone=max(cone,abs(float(np.linalg.norm(block[1:])-mus[c]*block[0])) if state=="sliding" else max(0.,float(np.linalg.norm(block[1:])-mus[c]*block[0])));works.append(float(block[1:]@slip))
  if state=="sliding":alignment.append(float(np.linalg.norm(block[1:]/np.linalg.norm(block[1:])+slip/np.linalg.norm(slip))))
  else:alignment.append(0.);stick_speed=max(stick_speed,float(np.linalg.norm(slip)))
 if normal>q["maximum_normal_complementarity_residual_n_m"] or cone>q["maximum_coulomb_residual_n_s"] or stick_speed>q["maximum_sticking_speed_m_s"] or max(alignment)>q["maximum_sliding_alignment_residual"] or max(works)>1e-10 or np.linalg.norm(delta[24:27])<=1e-6:raise MultibodyMonolithicCoulombError(f"response certificate differs: normal={normal}, cone={cone}, stick={stick_speed}, align={alignment}, work={works}, angular={delta[24:27]}")
 r={"schema":"worldmodel.multibody-monolithic-coulomb-response.v1","status":"joint_normals_coulomb_rigid_angular_response_verified","gate_5_evidence_identity":GATE5,"multibody_delassus_receipt_id":op["multibody_delassus_receipt_id"],"query_id":q["query_id"],"contact_order":list(CONTACTS),"feasible_active_set_count":len(solutions),"selected_regimes":list(regime),"pre_contact_velocity_frame_m_s":u.tolist(),"contact_impulse_frame_n_s":p.tolist(),"post_contact_velocity_frame_m_s":post.tolist(),"generalized_impulse":generalized.tolist(),"generalized_velocity_change":delta.tolist(),"rigid_linear_velocity_change_m_s":delta[21:24].tolist(),"rigid_angular_velocity_change_rad_s":delta[24:27].tolist(),"deformable_velocity_change_norm_m_s":float(np.linalg.norm(delta[:21])),"normal_complementarity_residual_n_m":normal,"coulomb_cone_residual_n_s":cone,"sticking_speed_residual_m_s":stick_speed,"maximum_dissipation_alignment_residuals":alignment,"frictional_work_j":works,"total_frictional_work_j":sum(works),"contact_objective_j":objective,"sequential_overwrite_used":False,"simulation_step_computed":True,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};r["multibody_coulomb_response_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
