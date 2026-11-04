from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.multicontact_lifecycle_no_zeno_audit import MulticontactLifecycleNoZenoAuditError,compile_multicontact_lifecycle_no_zeno_audit
from src.monolithic_two_contact_coulomb import _golden,_metric,compile_monolithic_two_contact_coulomb
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle
from src.stacked_multicontact_jacobian import compile_stacked_multicontact_jacobian
GATE7=("worldmodel.round648.multicontact-lifecycle-no-zeno-audit-evidence.v1","8e2e5d2b254724df7b10fbc88edf099e208b0c555c08f660bc4d0d8cbc5873c5","a8d7e741ee7bde5bca096fd460fd582b8b8eb3d4a6a8554ed3e309e192f8cbe4")
CONTACTS=("environment:n3--moving-plane","self:n0--n4-n5-n6")
class MulticontactUncertaintyRefinementAuditError(ValueError):pass
def _active_solve(W,u,mus,grid):
 regimes=(("sticking","sticking"),("sticking","sliding"),("sliding","sticking"),("sliding","sliding"));candidates=[]
 def candidate(regime,angles):
  B=np.zeros((6,sum(3 if x=="sticking" else 1 for x in regime)));rows=[];column=0
  for c,state in enumerate(regime):
   base=3*c
   if state=="sticking":B[base:base+3,column:column+3]=np.eye(3);rows.extend((base,base+1,base+2));column+=3
   else:B[base:base+3,column]=[1,mus[c]*math.cos(angles[c]),mus[c]*math.sin(angles[c])];rows.append(base);column+=1
  try:x=np.linalg.solve(W[np.asarray(rows)]@B,-u[np.asarray(rows)])
  except np.linalg.LinAlgError:return None
  p=B@x;post=u+W@p
  for c,state in enumerate(regime):
   b=p[3*c:3*c+3]
   if b[0]<=0 or np.linalg.norm(b[1:])>mus[c]*b[0]+1e-9:return None
   if state=="sliding" and np.linalg.norm(post[3*c+1:3*c+3])<1e-10:return None
  return float(u@p+.5*p@W@p),p,post
 for regime in regimes:
  sliding=[c for c,s in enumerate(regime) if s=="sliding"]
  if not sliding:item=candidate(regime,{})
  elif len(sliding)==1:
   c=sliding[0];samples=[(candidate(regime,{c:-math.pi+2*math.pi*i/grid}),-math.pi+2*math.pi*i/grid) for i in range(grid)];valid=[x for x in samples if x[0] is not None]
   if not valid:item=None
   else:
    center=min(valid,key=lambda x:x[0][0])[1];theta,_=_golden(lambda z:math.inf if candidate(regime,{c:z}) is None else candidate(regime,{c:z})[0],center,2*math.pi/grid,64);item=candidate(regime,{c:theta})
  else:
   best=None
   for i in range(grid):
    a=-math.pi+2*math.pi*i/grid
    for j in range(grid):
     b=-math.pi+2*math.pi*j/grid;trial=candidate(regime,{0:a,1:b})
     if trial is not None and (best is None or trial[0]<best[0]):best=(trial[0],a,b)
   if best is None:item=None
   else:
    a,b=best[1:]
    for _ in range(3):
     a,_=_golden(lambda z:math.inf if candidate(regime,{0:z,1:b}) is None else candidate(regime,{0:z,1:b})[0],a,2*math.pi/grid,64);b,_=_golden(lambda z:math.inf if candidate(regime,{0:a,1:z}) is None else candidate(regime,{0:a,1:z})[0],b,2*math.pi/grid,64)
    item=candidate(regime,{0:a,1:b})
  if item is not None:candidates.append((item[0],regime,item[1],item[2]))
 if not candidates:raise MulticontactUncertaintyRefinementAuditError("no uncertainty active set")
 return min(candidates,key=lambda x:(x[0],x[1]))
def compile_multicontact_uncertainty_refinement_audit(gate_paths:dict[str,Path],input_paths:dict[str,Path],query_path:Path)->dict[str,Any]:
 e=json.loads(gate_paths["gate7"].read_text(encoding="utf-8"));unsigned=dict(e);stored=unsigned.pop("evidence_identity",None)
 if e.get("schema")!=GATE7[0] or e.get("status")!="pass" or stored!=GATE7[1] or e.get("multicontact_lifecycle_receipt_id")!=GATE7[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise MulticontactUncertaintyRefinementAuditError("Gate 7 evidence differs")
 try:lifecycle=compile_multicontact_lifecycle_no_zeno_audit(gate_paths["gate1"],gate_paths["gate2"],gate_paths["gate3"],gate_paths["gate4"],gate_paths["gate5"],gate_paths["gate6"],input_paths["predecessor"],input_paths["mesh"],input_paths["scenario"],input_paths["event_query"],input_paths["jacobian_query"],input_paths["delassus_query"],input_paths["solve_query"],input_paths["transition_query"],input_paths["lifecycle_query"])
 except (MulticontactLifecycleNoZenoAuditError,OSError,ValueError) as exc:raise MulticontactUncertaintyRefinementAuditError(str(exc)) from exc
 if lifecycle["multicontact_lifecycle_receipt_id"]!=GATE7[2]:raise MulticontactUncertaintyRefinementAuditError("Gate 7 replay differs")
 q=json.loads(query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate7_evidence_identity","gate7_receipt_id","friction_intervals","event_time_offset_interval_s","implicit_substep_counts","active_set_angular_grid_count","minimum_observed_gap_convergence_rate","maximum_finest_self_gap_drift_m","authority"}
 if set(q)!=fields or q["schema"]!="worldmodel.multicontact-uncertainty-refinement-query.v1" or q["query_id"]!="round648-friction-timing-refinement-audit" or q["gate7_evidence_identity"]!=GATE7[1] or q["gate7_receipt_id"]!=GATE7[2] or q["friction_intervals"]!={CONTACTS[0]:[.19,.21],CONTACTS[1]:[.24,.26]} or q["event_time_offset_interval_s"]!=[-.00002,.00002] or q["implicit_substep_counts"]!=[32,64,128,256] or q["active_set_angular_grid_count"]!=128 or q["minimum_observed_gap_convergence_rate"]!=.9 or q["maximum_finest_self_gap_drift_m"]!=.00002 or q["authority"]!=AUTHORITY:raise MulticontactUncertaintyRefinementAuditError("uncertainty query differs")
 kin=compile_stacked_multicontact_jacobian(gate_paths["gate1"],gate_paths["gate2"],input_paths["predecessor"],input_paths["mesh"],input_paths["scenario"],input_paths["event_query"],input_paths["jacobian_query"]);impact=compile_monolithic_two_contact_coulomb(gate_paths["gate1"],gate_paths["gate2"],gate_paths["gate3"],gate_paths["gate4"],input_paths["predecessor"],input_paths["mesh"],input_paths["scenario"],input_paths["event_query"],input_paths["jacobian_query"],input_paths["delassus_query"],input_paths["solve_query"]);W=np.asarray(impact["projected_delassus_operator_kg_inverse"]);u=np.asarray(impact["pre_relative_velocity_frame_m_s"])
 corners=[]
 for mu0 in q["friction_intervals"][CONTACTS[0]]:
  for mu1 in q["friction_intervals"][CONTACTS[1]]:
   objective,regime,p,post=_active_solve(W,u,(mu0,mu1),q["active_set_angular_grid_count"]);corners.append({"friction_coefficients":[mu0,mu1],"selected_regimes":list(regime),"normal_impulses_n_s":[float(p[0]),float(p[3])],"friction_work_j":float(p[1:3]@post[1:3]+p[4:6]@post[4:6]),"objective":objective})
 if any(x["selected_regimes"]!=["sticking","sliding"] or min(x["normal_impulses_n_s"])<=0 or x["friction_work_j"]>1e-8 for x in corners):raise MulticontactUncertaintyRefinementAuditError("friction corner active set differs")
 mesh=json.loads(input_paths["mesh"].read_text());scenario=json.loads(input_paths["scenario"].read_text());jq=json.loads(input_paths["jacobian_query"].read_text());order=kin["node_order"];time=kin["evaluation_time_s"];duration=scenario["duration_s"];alpha=time/duration;x0=np.asarray([z for n in order for z in ((1-alpha)*np.asarray(scenario["start_position_m"][n])+alpha*np.asarray(scenario["end_position_m"][n]))]);ref=np.asarray([z for n in order for z in next(a["reference_position_m"] for a in mesh["nodes"] if a["node_id"]==n)]);v0=np.asarray([z for n in order for z in jq["nodal_velocity_m_s"][n]])+np.asarray(impact["post_generalized_velocity_change_m_s"]);mass=_metric(mesh,order,0,1e6);A=np.zeros((6,21))
 for g,n in enumerate(("n1","n2")):
  for axis in range(3):A[3*g+axis,3*order.index(n)+axis]=1
 J=np.asarray(kin["stacked_contact_jacobian"]);target=np.r_[np.zeros(6),kin["environment_plane_normal_speed_m_s"],0,0,0];face=scenario["self_contact"]["face_node_ids"];vertex=scenario["self_contact"]["vertex_node_id"];runs=[]
 for count in q["implicit_substep_counts"]:
  dt=(duration-time)/count;H=_metric(mesh,order,dt,1e6);K=(H-mass)/dt**2;Hi=np.linalg.inv(H);x=x0.copy();v=v0.copy()
  for _ in range(count):
   pos={n:x[3*i:3*i+3] for i,n in enumerate(order)};w,bary,region=closest_point_triangle(pos[vertex].tolist(),*(pos[n].tolist() for n in face));sep=pos[vertex]-np.asarray(w);normal=sep/np.linalg.norm(sep);row=np.zeros((1,21));row[0,3*order.index(vertex):3*order.index(vertex)+3]=normal
   for weight,n in zip(bary,face):row[0,3*order.index(n):3*order.index(n)+3]=-weight*normal
   B=np.vstack((A,J[:3],row));rhs=mass@v-dt*K@(x-ref);lam=np.linalg.solve(B@Hi@B.T,target-B@Hi@rhs);v=Hi@rhs+Hi@B.T@lam;x=x+dt*v
  pos={n:x[3*i:3*i+3] for i,n in enumerate(order)};w,bary,region=closest_point_triangle(pos[vertex].tolist(),*(pos[n].tolist() for n in face));gap=float(np.linalg.norm(pos[vertex]-np.asarray(w))-scenario["contact_thickness_m"]);runs.append({"substep_count":count,"self_gap_drift_m":gap,"absolute_self_gap_drift_m":abs(gap)})
 errors=[x["absolute_self_gap_drift_m"] for x in runs];rates=[math.log(errors[i]/errors[i+1],2) for i in range(len(errors)-1)]
 event_interval=[time+q["event_time_offset_interval_s"][0],time+q["event_time_offset_interval_s"][1]]
 if not all(errors[i+1]<errors[i] for i in range(3)) or min(rates)<q["minimum_observed_gap_convergence_rate"] or errors[-1]>q["maximum_finest_self_gap_drift_m"] or not 0<event_interval[0]<event_interval[1]<duration:raise MulticontactUncertaintyRefinementAuditError(f"refinement differs: errors={errors}, rates={rates}")
 receipt={"schema":"worldmodel.multicontact-uncertainty-refinement-audit.v1","status":"friction_active_set_timing_refinement_convergence_verified","gate7_evidence_identity":stored,"gate7_receipt_id":GATE7[2],"query_id":q["query_id"],"friction_corner_count":len(corners),"friction_corner_results":corners,"stable_active_set":["sticking","sliding"],"event_time_interval_s":event_interval,"event_interval_width_s":event_interval[1]-event_interval[0],"refinement_runs":runs,"observed_gap_convergence_rates":rates,"minimum_observed_gap_convergence_rate":min(rates),"finest_self_gap_drift_m":runs[-1]["self_gap_drift_m"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["multicontact_uncertainty_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
