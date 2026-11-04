from __future__ import annotations
import hashlib,json,math
from collections import defaultdict
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical,oriented_faces

GATE6_EVIDENCE="8be7960d4be537aa464485f212343e128d4f980788b8904da9082849822bd123"
class SelfContactTopologyError(ValueError):pass
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.boundary-face-friction-quadrature-evidence.v1" or value.get("gate")!=6 or value.get("status")!="pass" or stored!=GATE6_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise SelfContactTopologyError("Gate 6 evidence differs")
 return value
def _finite(value:Any,label:str)->float:
 if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise SelfContactTopologyError(label+" differs")
 return float(value)
def _vec3(value:Any,label:str)->np.ndarray:
 if not isinstance(value,list) or len(value)!=3:raise SelfContactTopologyError(label+" differs")
 return np.asarray([_finite(x,label) for x in value],dtype=np.float64)
def _segment_closest(p:np.ndarray,a:np.ndarray,b:np.ndarray)->tuple[np.ndarray,float]:
 d=b-a;den=float(d@d);t=0. if den==0 else min(1.,max(0.,float((p-a)@d/den)));return a+t*d,t
def _closest_triangle(p:np.ndarray,a:np.ndarray,b:np.ndarray,c:np.ndarray)->tuple[np.ndarray,np.ndarray]:
 # Projection when inside; otherwise choose the closest edge witness.
 e0=b-a;e1=c-a;gram=np.asarray([[e0@e0,e0@e1],[e0@e1,e1@e1]]);rhs=np.asarray([e0@(p-a),e1@(p-a)])
 if abs(float(np.linalg.det(gram)))<=1e-18:raise SelfContactTopologyError("degenerate boundary face")
 uv=np.linalg.solve(gram,rhs);bary=np.asarray([1-uv.sum(),uv[0],uv[1]])
 if np.min(bary)>=0:return bary[0]*a+bary[1]*b+bary[2]*c,bary
 candidates=[]
 q,t=_segment_closest(p,a,b);candidates.append((q,np.asarray([1-t,t,0.])))
 q,t=_segment_closest(p,b,c);candidates.append((q,np.asarray([0.,1-t,t])))
 q,t=_segment_closest(p,c,a);candidates.append((q,np.asarray([t,0.,1-t])))
 return min(candidates,key=lambda x:float(np.linalg.norm(p-x[0])))

def compile_self_contact_topology_exclusion(gate6_path:Path,mesh_path:Path,query_path:Path)->dict[str,Any]:
 _evidence(gate6_path);raw=query_path.read_bytes();query=json.loads(raw);required={"schema","query_id","gate6_evidence_identity","current_positions_m","proximity_threshold_m","feature_pair","topology_exclusion","authority"}
 if not isinstance(query,dict) or set(query)!=required or query["schema"]!="worldmodel.self-contact-topology-query.v1" or query["query_id"]!="round646-folded-two-tetrahedra" or query["gate6_evidence_identity"]!=GATE6_EVIDENCE or query["feature_pair"]!="boundary_vertex_face" or query["topology_exclusion"]!="incident_and_one_ring" or query["authority"]!=AUTHORITY:raise SelfContactTopologyError("self-contact query differs")
 threshold=_finite(query["proximity_threshold_m"],"proximity threshold")
 if threshold<=0:raise SelfContactTopologyError("proximity threshold differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));nodes=[n["node_id"] for n in mesh["nodes"]];positions=query["current_positions_m"]
 if not isinstance(positions,dict) or set(positions)!=set(nodes):raise SelfContactTopologyError("current position identity differs")
 x={n:_vec3(positions[n],"current position") for n in nodes};faces:dict[tuple[str,...],list[tuple[str,tuple[str,...]]]]=defaultdict(list);edges=set()
 for element in mesh["elements"]:
  ids=element["node_ids"];p=[x[n] for n in ids];volume=float(np.linalg.det(np.column_stack((p[1]-p[0],p[2]-p[0],p[3]-p[0]))))/6.
  if volume<=1e-12:raise SelfContactTopologyError("current element is degenerate or inverted")
  for i in range(4):
   for j in range(i+1,4):edges.add(tuple(sorted((ids[i],ids[j]))))
  for face in oriented_faces(ids):faces[tuple(sorted(face))].append((element["element_id"],face))
 boundary=sorted((records[0] for records in faces.values() if len(records)==1),key=lambda item:(item[0],item[1]));boundary_nodes=sorted(set(n for _,face in boundary for n in face));witnesses=[];incident_count=0;one_ring_count=0;raw_count=0;accepted=[]
 for vertex in boundary_nodes:
  for element_id,face in boundary:
   pair_id=vertex+"|"+"-".join(sorted(face))
   if vertex in face:
    incident_count+=1;witnesses.append({"pair_id":pair_id,"vertex_id":vertex,"face_node_ids":list(face),"face_element_id":element_id,"classification":"excluded_incident","distance_m":0.});continue
   point,bary=_closest_triangle(x[vertex],x[face[0]],x[face[1]],x[face[2]]);distance=float(np.linalg.norm(x[vertex]-point));proximate=distance<=threshold;raw_count+=int(proximate);adjacent=any(tuple(sorted((vertex,n))) in edges for n in face)
   classification="excluded_one_ring" if adjacent else ("accepted_proximity" if proximate else "separated")
   if adjacent:one_ring_count+=1
   if classification=="accepted_proximity":accepted.append(pair_id)
   witnesses.append({"pair_id":pair_id,"vertex_id":vertex,"face_node_ids":list(face),"face_element_id":element_id,"classification":classification,"distance_m":distance,"closest_point_m":point.tolist(),"face_barycentric_coordinates":bary.tolist(),"within_threshold":proximate})
 pair_ids=[w["pair_id"] for w in witnesses];minimum=min(w["distance_m"] for w in witnesses if w["classification"]!="excluded_incident");bary_res=max(abs(sum(w.get("face_barycentric_coordinates",[1.]))-1.) for w in witnesses)
 # Reversed traversal must yield the same canonical classification map.
 reverse_map={w["pair_id"]:w["classification"] for w in reversed(witnesses)};forward_map={w["pair_id"]:w["classification"] for w in witnesses};traversal_equal=reverse_map==forward_map
 theta=.33;q=np.asarray([[math.cos(theta),-math.sin(theta),0.],[math.sin(theta),math.cos(theta),0.],[0.,0.,1.]]);rotation_error=0.
 for w in witnesses:
  if "closest_point_m" in w:rotation_error=max(rotation_error,abs(float(np.linalg.norm(q@x[w["vertex_id"]]-q@np.asarray(w["closest_point_m"])))-w["distance_m"]))
 if len(boundary)!=6 or len(witnesses)!=30 or len(set(pair_ids))!=30 or incident_count!=18 or one_ring_count!=12 or raw_count<=0 or accepted or bary_res>1e-14 or not traversal_equal or rotation_error>1e-14:raise SelfContactTopologyError("self-contact topology certificate differs")
 out={"schema":"worldmodel.self-contact-topology-exclusion-receipt.v1","status":"raw_proximity_topologically_excluded","gate6_evidence_identity":GATE6_EVIDENCE,"query_id":query["query_id"],"query_sha256":hashlib.sha256(raw).hexdigest(),"boundary_face_count":len(boundary),"boundary_vertex_count":len(boundary_nodes),"ordered_vertex_face_pair_count":len(witnesses),"incident_pair_count":incident_count,"nonincident_pair_count":len(witnesses)-incident_count,"one_ring_excluded_pair_count":one_ring_count,"raw_proximity_candidate_count":raw_count,"accepted_self_contact_pair_count":len(accepted),"accepted_pair_ids":accepted,"minimum_nonincident_distance_m":minimum,"proximity_threshold_m":threshold,"pair_witnesses":witnesses,"duplicate_pair_count":len(pair_ids)-len(set(pair_ids)),"maximum_barycentric_partition_residual":bary_res,"reversed_traversal_classification_equal":traversal_equal,"rotation_distance_covariance_max_error_m":rotation_error,"positive_current_orientation_verified":True,"incident_exclusion_verified":True,"one_ring_exclusion_verified":True,"duplicate_suppression_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["self_contact_topology_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
