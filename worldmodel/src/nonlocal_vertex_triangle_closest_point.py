from __future__ import annotations
import hashlib,json,math
from collections import deque
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical,_faces,_volume
GATE1=("worldmodel.round647.nonlocal-tetrahedral-chain-contract-evidence.v1","7f7e1512f421f23ee6d0aaf308d792b4a256a79da3b6d30b60617e883abf6133","18f0f74979d9797ee3d6d07ba2064c09658a44e14dce68cf5e6db6ad347939e2")
class NonlocalClosestPointError(ValueError):pass
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _sub(a,b):return [x-y for x,y in zip(a,b)]
def _add(a,b):return [x+y for x,y in zip(a,b)]
def _scale(a,s):return [x*s for x in a]
def _norm(a):return math.sqrt(_dot(a,a))
def _cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def closest_point_triangle(p,a,b,c):
 ab=_sub(b,a);ac=_sub(c,a);ap=_sub(p,a);d1=_dot(ab,ap);d2=_dot(ac,ap)
 if d1<=0 and d2<=0:return a,[1.,0.,0.],"vertex_0"
 bp=_sub(p,b);d3=_dot(ab,bp);d4=_dot(ac,bp)
 if d3>=0 and d4<=d3:return b,[0.,1.,0.],"vertex_1"
 vc=d1*d4-d3*d2
 if vc<=0 and d1>=0 and d3<=0:
  v=d1/(d1-d3);return _add(a,_scale(ab,v)),[1-v,v,0.],"edge_01"
 cp=_sub(p,c);d5=_dot(ab,cp);d6=_dot(ac,cp)
 if d6>=0 and d5<=d6:return c,[0.,0.,1.],"vertex_2"
 vb=d5*d2-d1*d6
 if vb<=0 and d2>=0 and d6<=0:
  w=d2/(d2-d6);return _add(a,_scale(ac,w)),[1-w,0.,w],"edge_02"
 va=d3*d6-d5*d4
 if va<=0 and d4-d3>=0 and d5-d6>=0:
  w=(d4-d3)/((d4-d3)+(d5-d6));return _add(b,_scale(_sub(c,b),w)),[0.,1-w,w],"edge_12"
 denominator=va+vb+vc
 if denominator<=1e-24:raise NonlocalClosestPointError("degenerate triangle")
 v=vb/denominator;w=vc/denominator;return _add(a,_add(_scale(ab,v),_scale(ac,w))),[1-v-w,v,w],"face"
def _distance(graph,start,target):
 q=deque([(start,0)]);seen={start}
 while q:
  node,d=q.popleft()
  if node==target:return d
  for nxt in sorted(graph[node]):
   if nxt not in seen:seen.add(nxt);q.append((nxt,d+1))
 raise NonlocalClosestPointError("disconnected graph")
def compile_nonlocal_closest_points(gate1_path:Path,mesh_path:Path,query_path:Path)->dict[str,Any]:
 evidence=json.loads(gate1_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
 if evidence.get("schema")!=GATE1[0] or evidence.get("status")!="pass" or stored!=GATE1[1] or evidence.get("nonlocal_chain_receipt_id")!=GATE1[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise NonlocalClosestPointError("Gate 1 evidence differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));query=json.loads(query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate1_evidence_identity","gate1_receipt_id","current_position_m","required_pair","candidate_distance_m","excluded_graph_distance_edges","authority"}
 if not isinstance(query,dict) or set(query)!=fields or query["schema"]!="worldmodel.folded-nonlocal-closest-point-query.v1" or query["query_id"]!="round647-folded-nonlocal-query" or query["gate1_evidence_identity"]!=GATE1[1] or query["gate1_receipt_id"]!=GATE1[2] or query["required_pair"]!={"pair_id":"n0-terminal-face","vertex_node_id":"n0","face_node_ids":["n4","n5","n6"]} or query["candidate_distance_m"]!=.05 or query["excluded_graph_distance_edges"]!=1 or query["authority"]!=AUTHORITY:raise NonlocalClosestPointError("query differs")
 node_ids=[n["node_id"] for n in mesh["nodes"]];positions=query["current_position_m"]
 if set(positions)!=set(node_ids) or any(not isinstance(v,list) or len(v)!=3 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in v) for v in positions.values()):raise NonlocalClosestPointError("current position differs")
 incidence={};graph={n:set() for n in node_ids};current_volumes={}
 for element in mesh["elements"]:
  ids=element["node_ids"];volume=_volume([positions[n] for n in ids])
  if volume<=1e-10:raise NonlocalClosestPointError("current element inversion differs")
  current_volumes[element["element_id"]]=volume
  for i,a in enumerate(ids):
   for b in ids[i+1:]:graph[a].add(b);graph[b].add(a)
  for face in _faces(ids):incidence.setdefault(tuple(sorted(face)),0);incidence[tuple(sorted(face))]+=1
 boundary=sorted(face for face,count in incidence.items() if count==1);admissible=[];candidates=[]
 for face in boundary:
  a,b,c=(positions[n] for n in face)
  area2=_norm(_cross(_sub(b,a),_sub(c,a)))
  if area2<=1e-10:raise NonlocalClosestPointError("degenerate boundary triangle")
  for vertex in node_ids:
   if vertex in face:continue
   distances={node:_distance(graph,vertex,node) for node in face}
   if min(distances.values())<=query["excluded_graph_distance_edges"]:continue
   witness,bary,region=closest_point_triangle(positions[vertex],a,b,c);reconstructed=[sum(bary[j]*[a,b,c][j][i] for j in range(3)) for i in range(3)];residual=_norm(_sub(witness,reconstructed));separation=_sub(positions[vertex],witness);distance=_norm(separation)
   item={"pair_id":vertex+"--"+"-".join(face),"vertex_node_id":vertex,"face_node_ids":list(face),"topological_distance_edges":distances,"closest_point_m":witness,"barycentric_coordinates":bary,"feature_region":region,"distance_m":distance,"reconstruction_residual_m":residual}
   admissible.append(item)
   if distance<=query["candidate_distance_m"]:candidates.append(item)
 required=next((x for x in admissible if x["vertex_node_id"]=="n0" and x["face_node_ids"]==["n4","n5","n6"]),None)
 if required is None or required["feature_region"]!="face" or required["distance_m"]>=query["candidate_distance_m"] or min(required["barycentric_coordinates"])<=0 or required["reconstruction_residual_m"]>1e-12:raise NonlocalClosestPointError("required witness differs")
 if len(admissible)!=2 or len(candidates)!=1 or candidates[0]["pair_id"]!=required["pair_id"]:raise NonlocalClosestPointError("candidate set differs")
 receipt={"schema":"worldmodel.nonlocal-vertex-triangle-closest-point.v1","status":"nonlocal_closest_points_verified","gate1_evidence_identity":stored,"gate1_receipt_id":GATE1[2],"query_id":query["query_id"],"mesh_id":mesh["mesh_id"],"current_element_volume_m3":current_volumes,"boundary_face_count":len(boundary),"topology_admissible_pair_count":len(admissible),"proximity_candidate_count":len(candidates),"required_pair":required,"maximum_reconstruction_residual_m":max(x["reconstruction_residual_m"] for x in admissible),"minimum_current_element_volume_m3":min(current_volumes.values()),"repository_fixture_only":True,"collision_response_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["closest_point_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
