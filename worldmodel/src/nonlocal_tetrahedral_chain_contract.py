from __future__ import annotations
import hashlib,json,math
from collections import deque
from pathlib import Path
from typing import Any
AUTHORITY={"state_validation_permitted":True,"dynamics_execution_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
PREDECESSOR=("worldmodel.round646.packaging-regression-seal-evidence.v1","424fdb3b35ce1dcdce54c65d3af3f9db9e4e91a42d1b3a67f9b8372749189cd2")
class NonlocalTetrahedralChainError(ValueError):pass
def canonical(value:Any)->bytes:return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def _finite_vector(value:Any)->bool:return isinstance(value,list) and len(value)==3 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in value)
def _det(a,b,c):return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def _volume(points):
 a,b,c,d=points;return _det([b[i]-a[i] for i in range(3)],[c[i]-a[i] for i in range(3)],[d[i]-a[i] for i in range(3)])/6
def _faces(nodes):
 a,b,c,d=nodes;return [(b,c,d),(a,d,c),(a,b,d),(a,c,b)]
def _orientation(face):
 ordered=sorted(face);perm=[ordered.index(x) for x in face];inversions=sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3));return -1 if inversions%2 else 1
def _distance(graph,start,target):
 q=deque([(start,0)]);seen={start}
 while q:
  node,d=q.popleft()
  if node==target:return d
  for nxt in sorted(graph[node]):
   if nxt not in seen:seen.add(nxt);q.append((nxt,d+1))
 raise NonlocalTetrahedralChainError("disconnected graph")
def compile_nonlocal_tetrahedral_chain(predecessor_path:Path,mesh_path:Path)->dict[str,Any]:
 predecessor=json.loads(predecessor_path.read_text(encoding="utf-8"));unsigned=dict(predecessor);stored=unsigned.pop("evidence_identity",None)
 if predecessor.get("schema")!=PREDECESSOR[0] or predecessor.get("status")!="pass" or predecessor.get("seal_gate_closed") is not True or stored!=PREDECESSOR[1] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise NonlocalTetrahedralChainError("predecessor differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));fields={"schema","mesh_id","units","nodes","elements","material_regions","self_contact_policy","required_nonlocal_pairs","authority"}
 if not isinstance(mesh,dict) or set(mesh)!=fields or mesh["schema"]!="worldmodel.nonlocal-tetrahedral-chain.v1" or mesh["mesh_id"]!="round647-four-tetrahedron-chain" or mesh["units"]!={"length":"m","mass":"kg","density":"kg/m^3"} or mesh["authority"]!=AUTHORITY:raise NonlocalTetrahedralChainError("mesh contract differs")
 if mesh["material_regions"]!= [{"region_id":"soft-solid","density_kg_m3":1000}] or mesh["self_contact_policy"]!={"excluded_graph_distance_edges":1,"candidate_distance_m":.2,"surface_thickness_m":.01}:raise NonlocalTetrahedralChainError("material or policy differs")
 nodes=mesh["nodes"];elements=mesh["elements"]
 if not isinstance(nodes,list) or len(nodes)!=7 or not isinstance(elements,list) or len(elements)!=4:raise NonlocalTetrahedralChainError("mesh size differs")
 node_map={}
 for node in nodes:
  if not isinstance(node,dict) or set(node)!={"node_id","reference_position_m","current_position_m","mass_kg"} or node["node_id"] in node_map or not _finite_vector(node["reference_position_m"]) or not _finite_vector(node["current_position_m"]) or node["reference_position_m"]!=node["current_position_m"] or not isinstance(node["mass_kg"],(int,float)) or node["mass_kg"]<=0:raise NonlocalTetrahedralChainError("node differs")
  node_map[node["node_id"]]=node
 if list(node_map)!=[f"n{i}" for i in range(7)]:raise NonlocalTetrahedralChainError("node order differs")
 incidence={};graph={n:set() for n in node_map};volumes={};element_ids=[]
 for element in elements:
  if not isinstance(element,dict) or set(element)!={"element_id","node_ids","material_region"} or element["element_id"] in element_ids or element["material_region"]!="soft-solid" or len(element["node_ids"])!=4 or len(set(element["node_ids"]))!=4 or any(n not in node_map for n in element["node_ids"]):raise NonlocalTetrahedralChainError("element differs")
  element_ids.append(element["element_id"]);ids=element["node_ids"];volume=_volume([node_map[n]["reference_position_m"] for n in ids])
  if volume<=1e-12:raise NonlocalTetrahedralChainError("element orientation differs")
  volumes[element["element_id"]]=volume
  for i,a in enumerate(ids):
   for b in ids[i+1:]:graph[a].add(b);graph[b].add(a)
  for face in _faces(ids):incidence.setdefault(tuple(sorted(face)),[]).append({"element_id":element["element_id"],"orientation":_orientation(face)})
 if element_ids!=[f"t{i}" for i in range(4)] or any(len(v)>2 for v in incidence.values()):raise NonlocalTetrahedralChainError("element order or manifold differs")
 interior={f:v for f,v in incidence.items() if len(v)==2};boundary=[list(f) for f,v in incidence.items() if len(v)==1]
 if len(interior)!=3 or len(boundary)!=10 or any(sum(x["orientation"] for x in v)!=0 for v in interior.values()):raise NonlocalTetrahedralChainError("face complex differs")
 seen={"n0"};q=deque(["n0"])
 while q:
  for nxt in graph[q.popleft()]:
   if nxt not in seen:seen.add(nxt);q.append(nxt)
 if len(seen)!=7:raise NonlocalTetrahedralChainError("connectivity differs")
 required=mesh["required_nonlocal_pairs"]
 if required!= [{"pair_id":"n0-terminal-face","vertex_node_id":"n0","face_node_ids":["n4","n5","n6"],"minimum_vertex_to_face_node_graph_distance_edges":2}] or tuple(sorted(required[0]["face_node_ids"])) not in incidence or len(incidence[tuple(sorted(required[0]["face_node_ids"]))])!=1:raise NonlocalTetrahedralChainError("required pair differs")
 distances={n:_distance(graph,"n0",n) for n in required[0]["face_node_ids"]}
 if min(distances.values())!=2 or any(d<=mesh["self_contact_policy"]["excluded_graph_distance_edges"] for d in distances.values()):raise NonlocalTetrahedralChainError("pair is not nonlocal")
 total_volume=sum(volumes.values());expected_mass=1000*total_volume;declared_mass=sum(float(n["mass_kg"]) for n in nodes)
 if abs(declared_mass-expected_mass)>1e-9:raise NonlocalTetrahedralChainError("mass differs")
 receipt={"schema":"worldmodel.nonlocal-tetrahedral-chain-contract.v1","status":"nonlocal_chain_verified","predecessor_evidence_identity":stored,"mesh_id":mesh["mesh_id"],"node_count":7,"element_count":4,"element_reference_volume_m3":volumes,"total_reference_volume_m3":total_volume,"total_mass_kg":declared_mass,"interior_face_count":3,"boundary_face_count":10,"connected_component_count":1,"manifold_verified":True,"coherent_shared_face_orientation_verified":True,"required_nonlocal_pair_id":"n0-terminal-face","vertex_to_face_node_graph_distance_edges":distances,"minimum_graph_distance_edges":2,"excluded_graph_distance_edges":1,"nonlocal_pair_admissible":True,"repository_fixture_only":True,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["nonlocal_chain_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
