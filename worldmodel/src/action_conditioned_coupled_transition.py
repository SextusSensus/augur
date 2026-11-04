from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from scipy.optimize import root
from itertools import product
from src.action_conditioned_multibody_event_timing import compile_action_conditioned_events
from src.multibody_actuator_action_injection import compile_multibody_actuator_action
from src.multibody_contact_frame_jacobian import _operator
from src.multibody_coupled_delassus import compile_multibody_coupled_delassus
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical,_volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle

GATE2="2ee1016bbd6fe555177746b0465ec6f36a8d06fbd9fd85a88e70816e7bc83799"
class ActionConditionedTransitionError(ValueError):pass
def _verified(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text(encoding="utf-8"));u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round650.action-conditioned-multibody-event-timing-evidence.v1" or v.get("gate")!=2 or v.get("status")!="pass" or stored!=GATE2 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise ActionConditionedTransitionError("Gate 2 evidence differs")
 return v
def _solve(J,bias,qdot,Hinv,mus):
 u=J@qdot+bias;W=J@Hinv@J.T;n=len(mus);solutions=[]
 for regime in product(("sticking","sliding"),repeat=n):
  sliding=[i for i,s in enumerate(regime) if s=="sliding"]
  def candidate(theta):
   cols=sum(3 if s=="sticking" else 1 for s in regime);B=np.zeros((3*n,cols));rows=[];col=0
   for i,s in enumerate(regime):
    if s=="sticking":B[3*i:3*i+3,col:col+3]=np.eye(3);rows.extend((3*i,3*i+1,3*i+2));col+=3
    else:B[3*i:3*i+3,col]=[1,mus[i]*math.cos(theta[i]),mus[i]*math.sin(theta[i])];rows.append(3*i);col+=1
   try:x=np.linalg.solve(W[np.array(rows)]@B,-u[np.array(rows)])
   except np.linalg.LinAlgError:return None
   p=B@x;post=u+W@p
   if any(p[3*i]<=0 or np.linalg.norm(p[3*i+1:3*i+3])>mus[i]*p[3*i]+1e-8 for i in range(n)):return None
   if any(regime[i]=="sliding" and np.linalg.norm(post[3*i+1:3*i+3])<1e-10 for i in range(n)):return None
   return p,post
  if not sliding:item=candidate({})
  else:
   start={i:math.atan2(-u[3*i+2],-u[3*i+1]) for i in sliding};trials=[]
   def stat(z):
    th={i:float(z[j]) for j,i in enumerate(sliding)};it=candidate(th)
    if it is None:return np.ones(len(sliding))*1e6
    post=it[1];return np.array([-math.sin(th[i])*post[3*i+1]+math.cos(th[i])*post[3*i+2] for i in sliding])
   seeds=[]
   for grid_index in product(range(32),repeat=len(sliding)):
    z=np.array([-math.pi+2*math.pi*k/32 for k in grid_index]);th={i:float(z[j]) for j,i in enumerate(sliding)};it=candidate(th)
    if it is not None:seeds.append((float(u@it[0]+.5*it[0]@W@it[0]),z))
   for _,z in sorted(seeds,key=lambda z:z[0])[:8]:
    sol=root(stat,z,tol=1e-12);th={i:float(sol.x[j]) for j,i in enumerate(sliding)};it=candidate(th)
    if sol.success and it is not None:
     ok=all(float(np.linalg.norm(it[0][3*i+1:3*i+3]/np.linalg.norm(it[0][3*i+1:3*i+3])+it[1][3*i+1:3*i+3]/np.linalg.norm(it[1][3*i+1:3*i+3])))<1e-5 for i in sliding)
     if ok:trials.append(it)
   item=min(trials,key=lambda it:float(u@it[0]+.5*it[0]@W@it[0])) if trials else None
  if item is not None:solutions.append((float(u@item[0]+.5*item[0]@W@item[0]),regime,item))
 if not solutions:raise ActionConditionedTransitionError("contact solve failed")
 _,regime,(p,post)=min(solutions,key=lambda z:z[0]);delta=Hinv@J.T@p;normal=max(abs(float(p[3*i]*post[3*i])) for i in range(n));cone=max(max(0.,float(np.linalg.norm(p[3*i+1:3*i+3])-mus[i]*p[3*i])) if regime[i]=="sticking" else abs(float(np.linalg.norm(p[3*i+1:3*i+3])-mus[i]*p[3*i])) for i in range(n));align=[]
 for i,s in enumerate(regime):
  align.append(0. if s=="sticking" else float(np.linalg.norm(p[3*i+1:3*i+3]/np.linalg.norm(p[3*i+1:3*i+3])+post[3*i+1:3*i+3]/np.linalg.norm(post[3*i+1:3*i+3]))))
 return {"regime":list(regime),"pre":u,"post":post,"impulse":p,"delta":delta,"normal":normal,"cone":cone,"alignment":max(align),"friction_work":sum(float(p[3*i+1:3*i+3]@post[3*i+1:3*i+3]) for i in range(n)),"W":W}
def compile_action_conditioned_coupled_transition(gate2_path:Path,gate1_path:Path,request_path:Path,examples_root:Path,evidence_root:Path,action_path:Path,event_query_path:Path,transition_query_path:Path)->dict[str,Any]:
 ev=_verified(gate2_path);req=json.loads(request_path.read_text());ip={k:(examples_root/v).resolve() for k,v in req["inputs"].items()};ep={k:(evidence_root/v).resolve() for k,v in req["evidence_files"].items()};round649=(evidence_root/"round-649-packaging-regression-seal-evidence.json").resolve()
 events=compile_action_conditioned_events(gate1_path,round649,ip["mesh"],ip["scene"],action_path,event_query_path);action=compile_multibody_actuator_action(round649,ip["scene"],action_path)
 if events["action_conditioned_event_receipt_id"]!=ev["action_conditioned_event_receipt_id"]:raise ActionConditionedTransitionError("Gate 2 receipt differs")
 q=json.loads(transition_query_path.read_text());expected={"schema":"worldmodel.action-conditioned-coupled-transition-query.v1","query_id":"round650-two-event-action-conditioned-transition","gate_2_evidence_identity":GATE2,"branch_ids":["reverse","hold","forward"],"event_schedule":"environment_impact_then_persistent_environment_plus_interbody_contact","environment_impact_law":{"restitution":0.,"friction_coefficient":.3},"interbody_arrival_law":{"restitution":0.,"friction_coefficient":.4,"solve_with_active_environment_contact":True},"contact_solver":"monolithic_circular_coulomb_maximum_dissipation","action_integration":"piecewise_constant_generalized_force","deformable_integrator":"backward_euler_linear_graph_elasticity","rigid_orientation_integrator":"spatial_angular_velocity_exponential_map","postevent_substep_s":.001,"event_redetection_step_s":.00001,"maximum_normal_complementarity_residual_n_m":1e-8,"maximum_coulomb_residual_n_s":1e-8,"maximum_sliding_alignment_residual":1e-5,"minimum_terminal_element_volume_m3":.02,"maximum_orientation_norm_error":1e-12,"maximum_environment_penetration_m":1e-10,"maximum_preprojection_interbody_drift_m":.0003,"authority":AUTHORITY}
 if q!=expected:raise ActionConditionedTransitionError("transition query differs")
 op=compile_multibody_coupled_delassus(ep["gate4"],ep["gate3"],ep["gate2"],ep["gate1"],ep["predecessor"],ip["mesh"],ip["scene"],ip["candidate_query"],ip["event_query"],ip["jacobian_query"],ip["delassus_query"]);H=np.array(op["effective_metric"],float);Hinv=np.linalg.inv(H);tau=np.array(action["generalized_force_n_and_n_m"],float);scene=json.loads(ip["scene"].read_text());mesh=json.loads(ip["mesh"].read_text());nodes=sorted(mesh["nodes"],key=lambda z:z["node_id"]);ids=[z["node_id"] for z in nodes];idx={z:i for i,z in enumerate(ids)};x_ref=np.array([z["current_position_m"] for z in nodes],float);masses=np.array([z["mass_kg"] for z in nodes],float);M=np.diag(np.repeat(masses,3));L=np.zeros((7,7));edges=set()
 for element in mesh["elements"]:
  for i,a in enumerate(element["node_ids"]):
   for b in element["node_ids"][i+1:]:edges.add(tuple(sorted((a,b))))
 for a,b in edges:i=idx[a];j=idx[b];L[i,i]+=1;L[j,j]+=1;L[i,j]-=1;L[j,i]-=1
 K=2000*np.kron(L,np.eye(3));rigid=scene["bodies"][1];env=scene["environment"];normal=np.array(env["normal"],float);plane_speed=(env["end_offset_m"]-env["start_offset_m"])/scene["duration_s"];plane_velocity=plane_speed*normal;face_ids=scene["contacts"][0]["face_node_ids"];h=scene["duration_s"]
 def plane_offset(t):return env["start_offset_m"]+plane_speed*t
 def geometry(x,center):
  nd={ids[i]:x[i] for i in range(7)};w,bary,region=closest_point_triangle(center.tolist(),*(nd[n].tolist() for n in face_ids));return nd,np.array(w),np.array(bary),region
 branches=[]
 for eb in events["branches"]:
  scale=eb["command_scale"];x=x_ref.copy();center=np.array(rigid["start_center_m"],float);v=np.zeros((7,3));rv=np.array(rigid["start_linear_velocity_m_s"],float);omega=np.array(rigid["start_angular_velocity_rad_s"],float);a_def=(scale*tau[:21]/np.repeat(masses,3)).reshape(7,3);a_r=scale*tau[21:24]/rigid["mass_kg"];alpha=scale*np.linalg.solve(np.array(rigid["body_inertia_kg_m2"],float),tau[24:27]);te=eb["environment_event_time_s"]
  x=x+.5*a_def*te*te;v=a_def*te;center=center+rv*te+.5*a_r*te*te;rv=rv+a_r*te;omega=omega+alpha*te;nd,w,bary,region=geometry(x,center);J6,bias6,frames=_operator(nd,center,face_ids,bary,rigid["radius_m"],normal,plane_velocity);first=_solve(J6[:3],bias6[:3],np.r_[v.reshape(-1),rv,omega],Hinv,.3*np.ones(1));qdot=np.r_[v.reshape(-1),rv,omega]+first["delta"];v=qdot[:21].reshape(7,3);rv=qdot[21:24];omega=qdot[24:27];gprev=float(np.linalg.norm(center-w)-rigid["radius_m"]);t=te;dt=q["event_redetection_step_s"];inter_time=None
  while t<h-1e-15:
   step=min(dt,h-t);A=M+step*step*K;vv=np.linalg.solve(A,M@v.reshape(-1)-step*K@(x.reshape(-1)-x_ref.reshape(-1))+step*scale*tau[:21]);v=vv.reshape(7,3);x=x+step*v;rv=rv+step*a_r;omega=omega+step*alpha;center=center+step*rv;t+=step
   gap_env=-center[2]-plane_offset(t)-rigid["radius_m"]
   if gap_env<0:center=center+normal*(-gap_env)
   normal_rel=float(normal@(rv-plane_velocity))
   if normal_rel<0:rv=rv-normal*normal_rel
   nd,w,bary,region=geometry(x,center);gap=float(np.linalg.norm(center-w)-rigid["radius_m"])
   if gprev>0>=gap:inter_time=t;break
   gprev=gap
  if inter_time is None:raise ActionConditionedTransitionError("inter-body event not redetected")
  J6,bias6,frames=_operator(nd,center,face_ids,bary,rigid["radius_m"],normal,plane_velocity);second=_solve(J6,bias6,np.r_[v.reshape(-1),rv,omega],Hinv,np.array([.3,.4]));qdot=np.r_[v.reshape(-1),rv,omega]+second["delta"];v=qdot[:21].reshape(7,3);rv=qdot[21:24];omega=qdot[24:27];substeps=0;max_pen=0.;max_inter_drift=0.
  while t<h-1e-15:
   step=min(q["postevent_substep_s"],h-t);A=M+step*step*K;vv=np.linalg.solve(A,M@v.reshape(-1)-step*K@(x.reshape(-1)-x_ref.reshape(-1))+step*scale*tau[:21]);v=vv.reshape(7,3);x=x+step*v;rv=rv+step*a_r;omega=omega+step*alpha;center=center+step*rv;t+=step;gap_env=-center[2]-plane_offset(t)-rigid["radius_m"];max_pen=max(max_pen,max(0.,-gap_env))
   if gap_env<0:center=center+normal*(-gap_env)
   normal_rel=float(normal@(rv-plane_velocity))
   if normal_rel<0:rv=rv-normal*normal_rel
   nd,w,bary,region=geometry(x,center);gap_inter=float(np.linalg.norm(center-w)-rigid["radius_m"]);max_inter_drift=max(max_inter_drift,max(0.,-gap_inter))
   for _ in range(12):
    nd,w,bary,region=geometry(x,center);gap_inter=float(np.linalg.norm(center-w)-rigid["radius_m"])
    if gap_inter<0:center=center+(center-w)/np.linalg.norm(center-w)*(-gap_inter)
    gap_env=-center[2]-plane_offset(t)-rigid["radius_m"]
    if gap_env<0:center=center+normal*(-gap_env)
    if gap_inter>=-1e-12 and gap_env>=-1e-12:break
   substeps+=1
  angle=float(np.linalg.norm(omega)*h);quat=np.array([1.,0.,0.,0.]) if np.linalg.norm(omega)==0 else np.r_[math.cos(angle/2),omega/np.linalg.norm(omega)*math.sin(angle/2)];orientation=abs(float(quat@quat)-1);pos={ids[i]:x[i].tolist() for i in range(7)};volumes={e["element_id"]:_volume([pos[n] for n in e["node_ids"]]) for e in mesh["elements"]};nd,w,bary,region=geometry(x,center);inter_gap=float(np.linalg.norm(center-w)-rigid["radius_m"]);env_gap=float(-center[2]-plane_offset(h)-rigid["radius_m"])
  if max(first["normal"],second["normal"])>q["maximum_normal_complementarity_residual_n_m"] or max(first["cone"],second["cone"])>q["maximum_coulomb_residual_n_s"] or max(first["alignment"],second["alignment"])>q["maximum_sliding_alignment_residual"] or min(volumes.values())<q["minimum_terminal_element_volume_m3"] or orientation>q["maximum_orientation_norm_error"] or max_pen>1e-3 or max_inter_drift>q["maximum_preprojection_interbody_drift_m"] or env_gap < -q["maximum_environment_penetration_m"] or inter_gap < -1e-10:raise ActionConditionedTransitionError(f"branch certificate differs: branch={eb['branch_id']} normal={first['normal'],second['normal']} cone={first['cone'],second['cone']} align={first['alignment'],second['alignment']} volume={min(volumes.values())} orientation={orientation} penetration={max_pen} inter_drift={max_inter_drift} env_gap={env_gap} inter_gap={inter_gap}")
  branches.append({"branch_id":eb["branch_id"],"command_scale":scale,"predicted_free_environment_event_time_s":te,"redetected_interbody_event_time_s":inter_time,"event_time_revision_s":inter_time-eb["interbody_event_time_s"],"environment_impact":{"regime":first["regime"],"impulse_n_s":first["impulse"].tolist(),"normal_complementarity_residual_n_m":first["normal"],"coulomb_residual_n_s":first["cone"],"alignment_residual":first["alignment"],"friction_work_j":first["friction_work"]},"coupled_arrival_response":{"regimes":second["regime"],"impulse_n_s":second["impulse"].tolist(),"normal_complementarity_residual_n_m":second["normal"],"coulomb_residual_n_s":second["cone"],"alignment_residual":second["alignment"],"friction_work_j":second["friction_work"],"cross_contact_block_frobenius":float(np.linalg.norm(second["W"][:3,3:]))},"terminal_state":{"time_s":h,"deformable_position_m":pos,"deformable_velocity_m_s":{ids[i]:v[i].tolist() for i in range(7)},"rigid_center_m":center.tolist(),"rigid_linear_velocity_m_s":rv.tolist(),"rigid_angular_velocity_rad_s":omega.tolist(),"rigid_orientation_quaternion_wxyz":quat.tolist(),"terminal_environment_gap_m":env_gap,"terminal_interbody_gap_m":inter_gap,"minimum_element_volume_m3":min(volumes.values()),"orientation_norm_error":orientation},"postarrival_substep_count":substeps,"maximum_preprojection_environment_penetration_m":max_pen,"maximum_preprojection_interbody_drift_m":max_inter_drift})
 centers=[np.array(z["terminal_state"]["rigid_center_m"]) for z in branches]
 if min(np.linalg.norm(centers[i]-centers[j]) for i in range(3) for j in range(i))<=1e-8:raise ActionConditionedTransitionError("action branches do not diverge")
 r={"schema":"worldmodel.action-conditioned-coupled-transition.v1","status":"two_event_action_conditioned_next_states_verified","gate_2_evidence_identity":GATE2,"action_conditioned_event_receipt_id":events["action_conditioned_event_receipt_id"],"multibody_action_receipt_id":action["multibody_action_receipt_id"],"query_id":q["query_id"],"branch_count":3,"branches":branches,"complete_next_states_returned":True,"distinct_terminal_state_count":3,"event_redetection_performed":True,"sequential_contact_overwrite_used":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};r["action_conditioned_transition_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
