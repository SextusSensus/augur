from __future__ import annotations
import hashlib,json,math
from collections import defaultdict
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical,oriented_faces

GATE5_EVIDENCE="8b62b5c81c5ed19fefb116c961239555abace5f078f10e7e524f7e84c1192a46"
class SurfaceFrictionQuadratureError(ValueError):pass
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.monolithic-equality-contact-solve-evidence.v1" or value.get("gate")!=5 or value.get("status")!="pass" or stored!=GATE5_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise SurfaceFrictionQuadratureError("Gate 5 evidence differs")
 return value
def _finite(value:Any,label:str)->float:
 if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise SurfaceFrictionQuadratureError(label+" differs")
 return float(value)
def _vec3(value:Any,label:str)->np.ndarray:
 if not isinstance(value,list) or len(value)!=3:raise SurfaceFrictionQuadratureError(label+" differs")
 return np.asarray([_finite(x,label) for x in value],dtype=np.float64)
def _clean(value:np.ndarray,threshold:float=1e-12)->list[Any]:
 a=np.asarray(value,dtype=np.float64).copy();a[np.abs(a)<threshold]=0.;return a.tolist()

def compile_boundary_face_friction_quadrature(gate5_path:Path,mesh_path:Path,request_path:Path)->dict[str,Any]:
 _evidence(gate5_path);raw=request_path.read_bytes();request=json.loads(raw);required={"schema","request_id","gate5_evidence_identity","face_node_ids","obstacle_plane","normal_impulse_density_n_s_m2","friction_coefficient","nodal_relative_velocity_m_s","quadrature_rule","authority"}
 if not isinstance(request,dict) or set(request)!=required or request["schema"]!="worldmodel.boundary-face-coulomb-quadrature-request.v1" or request["request_id"]!="round646-floor-face-sliding" or request["gate5_evidence_identity"]!=GATE5_EVIDENCE or request["quadrature_rule"]!="triangle_degree2_three_point" or request["authority"]!=AUTHORITY:raise SurfaceFrictionQuadratureError("surface request differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));positions={n["node_id"]:np.asarray(n["reference_position_m"],dtype=np.float64) for n in mesh["nodes"]};face_ids=request["face_node_ids"]
 if not isinstance(face_ids,list) or len(face_ids)!=3 or len(set(face_ids))!=3 or any(n not in positions for n in face_ids):raise SurfaceFrictionQuadratureError("face identity differs")
 records:dict[tuple[str,...],list[tuple[str,tuple[str,...]]]]=defaultdict(list)
 for element in mesh["elements"]:
  for face in oriented_faces(element["node_ids"]):records[tuple(sorted(face))].append((element["element_id"],face))
 incidence=records.get(tuple(sorted(face_ids)),[])
 if len(incidence)!=1 or list(incidence[0][1])!=face_ids:raise SurfaceFrictionQuadratureError("requested face is not the oriented boundary face")
 x=np.asarray([positions[n] for n in face_ids]);cross=np.cross(x[1]-x[0],x[2]-x[0]);area=.5*float(np.linalg.norm(cross))
 if area<=1e-15:raise SurfaceFrictionQuadratureError("face area differs")
 outward=cross/np.linalg.norm(cross);plane=request["obstacle_plane"]
 if not isinstance(plane,dict) or set(plane)!={"point_m","normal"}:raise SurfaceFrictionQuadratureError("plane differs")
 point=_vec3(plane["point_m"],"plane point");normal=_vec3(plane["normal"],"normal")
 if abs(float(np.linalg.norm(normal))-1.)>1e-12 or float(normal@outward)>-1+1e-12:raise SurfaceFrictionQuadratureError("contact normal must oppose outward face normal")
 gaps=(x-point)@normal
 if np.max(np.abs(gaps))>1e-12:raise SurfaceFrictionQuadratureError("face is not on contact plane")
 pn=_finite(request["normal_impulse_density_n_s_m2"],"normal impulse density");mu=_finite(request["friction_coefficient"],"friction coefficient")
 if pn<0 or not 0<=mu<=10:raise SurfaceFrictionQuadratureError("friction parameters differ")
 velocities=request["nodal_relative_velocity_m_s"]
 if not isinstance(velocities,dict) or set(velocities)!=set(face_ids):raise SurfaceFrictionQuadratureError("nodal velocity identity differs")
 nodal_velocity=np.asarray([_vec3(velocities[n],"nodal velocity") for n in face_ids]);bary=np.asarray([[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]],dtype=np.float64);weights=np.full(3,area/3.);nodal_impulse=np.zeros((3,3));quadrature=[];total_normal=np.zeros(3);total_tangent=np.zeros(3);friction_work=0.
 for qi,(shape,weight) in enumerate(zip(bary,weights)):
  location=shape@x;velocity=shape@nodal_velocity;vn=float(normal@velocity);vt=velocity-vn*normal;speed=float(np.linalg.norm(vt));normal_density=pn*normal
  tangent_density=np.zeros(3) if speed<=1e-14 or mu==0 or pn==0 else -mu*pn*vt/speed
  total_density=normal_density+tangent_density;impulse=weight*total_density
  for a in range(3):nodal_impulse[a]+=shape[a]*impulse
  total_normal+=weight*normal_density;total_tangent+=weight*tangent_density;friction_work+=weight*float(tangent_density@vt)
  quadrature.append({"quadrature_index":qi,"barycentric_coordinates":shape.tolist(),"weight_m2":float(weight),"position_m":location.tolist(),"relative_velocity_m_s":velocity.tolist(),"normal_velocity_m_s":vn,"tangential_speed_m_s":speed,"normal_impulse_density_n_s_m2":normal_density.tolist(),"tangential_impulse_density_n_s_m2":tangent_density.tolist(),"coulomb_limit_n_s_m2":mu*pn,"regime":"frictionless" if mu==0 or pn==0 else ("stick_zero_slip" if speed<=1e-14 else "sliding")})
  if np.linalg.norm(tangent_density)>mu*pn+1e-12 or (speed>1e-14 and abs(np.linalg.norm(tangent_density)-mu*pn)>1e-12) or float(tangent_density@vt)>1e-12:raise SurfaceFrictionQuadratureError("Coulomb maximum dissipation differs")
 total=total_normal+total_tangent;centroid=np.mean(x,axis=0);moment=np.sum([np.cross(x[i],nodal_impulse[i]) for i in range(3)],axis=0);expected_moment=np.cross(centroid,total)
 partition=float(np.max(np.abs(np.sum(bary,axis=1)-1.)));linear_moment=np.sum([weights[i]*np.asarray(quadrature[i]["position_m"]) for i in range(3)],axis=0);expected_linear=area*centroid
 second=np.zeros((3,3))
 for i in range(3):q=np.asarray(quadrature[i]["position_m"]);second+=weights[i]*np.outer(q,q)
 expected_second=area/12.*(sum((np.outer(p,p) for p in x),np.zeros((3,3)))+9*np.outer(centroid,centroid));degree2_error=max(float(np.max(np.abs(linear_moment-expected_linear))),float(np.max(np.abs(second-expected_second))))
 force_balance=float(np.linalg.norm(np.sum(nodal_impulse,axis=0)-total));moment_error=float(np.linalg.norm(moment-expected_moment));cone_residual=max(float(np.linalg.norm(q["tangential_impulse_density_n_s_m2"])-q["coulomb_limit_n_s_m2"]) for q in quadrature)
 theta=.29;qrot=np.asarray([[math.cos(theta),-math.sin(theta),0.],[math.sin(theta),math.cos(theta),0.],[0.,0.,1.]]);rot_total=qrot@total;rot_nodal=(qrot@nodal_impulse.T).T;rotation_error=max(float(np.linalg.norm(np.sum(rot_nodal,axis=0)-rot_total)),float(np.linalg.norm(qrot@moment-np.sum([np.cross(qrot@x[i],rot_nodal[i]) for i in range(3)],axis=0))))
 if partition>1e-15 or degree2_error>1e-14 or force_balance>1e-12 or moment_error>1e-12 or cone_residual>1e-12 or friction_work>1e-12 or rotation_error>1e-12:raise SurfaceFrictionQuadratureError("surface quadrature certificate differs")
 out={"schema":"worldmodel.boundary-face-coulomb-quadrature-receipt.v1","status":"boundary_surface_friction_quadrature_verified","gate5_evidence_identity":GATE5_EVIDENCE,"request_id":request["request_id"],"request_sha256":hashlib.sha256(raw).hexdigest(),"face_node_ids":face_ids,"incident_element_id":incidence[0][0],"face_area_m2":area,"outward_surface_normal":outward.tolist(),"contact_normal":normal.tolist(),"maximum_initial_gap_m":float(np.max(np.abs(gaps))),"quadrature_rule":request["quadrature_rule"],"quadrature_points":quadrature,"quadrature_weight_sum_m2":float(np.sum(weights)),"partition_of_unity_residual":partition,"degree2_moment_max_error":degree2_error,"normal_impulse_n_s":_clean(total_normal),"tangential_impulse_n_s":_clean(total_tangent),"total_surface_impulse_n_s":_clean(total),"nodal_impulses_n_s":{face_ids[i]:_clean(nodal_impulse[i]) for i in range(3)},"surface_impulse_balance_residual_n_s":force_balance,"surface_impulse_moment_n_s_m":_clean(moment),"surface_moment_balance_residual_n_s_m":moment_error,"maximum_coulomb_cone_residual_n_s_m2":cone_residual,"frictional_work_j":friction_work,"rotation_covariance_max_error":rotation_error,"surface_quadrature_verified":True,"coulomb_maximum_dissipation_verified":True,"conservative_nodal_transfer_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["surface_quadrature_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
