from __future__ import annotations
import hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from typing import Any

AUTHORITY={"state_validation_permitted":True,"dynamics_execution_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class ConformingMeshContractError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise ConformingMeshContractError(label+" fields differ")
 return v
def finite(v:Any,label:str)->float:
 if not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v):raise ConformingMeshContractError(label+" differs")
 return float(v)
def vec3(v:Any,label:str)->list[float]:
 if not isinstance(v,list) or len(v)!=3:raise ConformingMeshContractError(label+" differs")
 return [finite(x,label) for x in v]
def sub(a:list[float],b:list[float])->list[float]:return [a[i]-b[i] for i in range(3)]
def det3(a:list[float],b:list[float],c:list[float])->float:return a[0]*(b[1]*c[2]-b[2]*c[1])-b[0]*(a[1]*c[2]-a[2]*c[1])+c[0]*(a[1]*b[2]-a[2]*b[1])
def oriented_faces(ids:list[str])->list[tuple[str,str,str]]:
 a,b,c,d=ids;return [(b,c,d),(a,d,c),(a,b,d),(a,c,b)]
def cyclic_equal(a:tuple[str,...],b:tuple[str,...])->bool:return any(a==b[i:]+b[:i] for i in range(len(b)))
def opposite(a:tuple[str,...],b:tuple[str,...])->bool:return cyclic_equal(a,tuple(reversed(b)))

def compile_conforming_mesh_contract(path:Path)->dict[str,Any]:
 raw=path.read_bytes();value=json.loads(raw);exact(value,{"schema","mesh_id","frame","time","nodes","elements","material_regions","boundary_conditions","external_forces","authority"},"mesh")
 frame={"frame_id":"world","handedness":"right","position_unit":"m","velocity_unit":"m/s","force_unit":"N","mass_unit":"kg","time_unit":"s"}
 if value["schema"]!="worldmodel.dimensioned-conforming-tetrahedral-mesh.v1" or not isinstance(value["mesh_id"],str) or not value["mesh_id"] or value["frame"]!=frame or value["authority"]!=AUTHORITY:raise ConformingMeshContractError("mesh boundary differs")
 exact(value["time"],{"tick","seconds"},"time")
 if not isinstance(value["time"]["tick"],int) or value["time"]["tick"]<0 or finite(value["time"]["seconds"],"time")<0:raise ConformingMeshContractError("time differs")
 if not isinstance(value["nodes"],list) or len(value["nodes"])<5:raise ConformingMeshContractError("node count differs")
 nodes={};refs={};declared_mass={};maximum_speed=0.
 for node in value["nodes"]:
  exact(node,{"node_id","reference_position_m","position_m","velocity_m_s","mass_kg"},"node");nid=node["node_id"]
  if not isinstance(nid,str) or not nid or nid in nodes:raise ConformingMeshContractError("node identity differs")
  refs[nid]=vec3(node["reference_position_m"],"reference position");vec3(node["position_m"],"position");velocity=vec3(node["velocity_m_s"],"velocity");mass=finite(node["mass_kg"],"mass")
  if mass<=0:raise ConformingMeshContractError("mass differs")
  nodes[nid]=node;declared_mass[nid]=mass;maximum_speed=max(maximum_speed,math.sqrt(sum(x*x for x in velocity)))
 if not isinstance(value["material_regions"],list) or not value["material_regions"]:raise ConformingMeshContractError("materials differ")
 regions={}
 for material in value["material_regions"]:
  exact(material,{"material_region_id","model","density_kg_m3","young_modulus_pa","poisson_ratio","parameter_source"},"material");rid=material["material_region_id"]
  density=finite(material["density_kg_m3"],"density");young=finite(material["young_modulus_pa"],"Young modulus");nu=finite(material["poisson_ratio"],"Poisson ratio")
  if not isinstance(rid,str) or not rid or rid in regions or material["model"]!="isotropic_hyperelastic" or density<=0 or young<=0 or not -1.<nu<.5 or material["parameter_source"]!="declared_fixture":raise ConformingMeshContractError("material differs")
  regions[rid]=material
 if not isinstance(value["elements"],list) or len(value["elements"])<2:raise ConformingMeshContractError("element count differs")
 elements=set();tet_sets=set();volumes={};assembled={x:0. for x in nodes};face_records:dict[tuple[str,...],list[tuple[str,tuple[str,...]]]]=defaultdict(list)
 for element in value["elements"]:
  exact(element,{"element_id","node_ids","material_region_id","orientation","reference_volume_unit"},"element");eid=element["element_id"];ids=element["node_ids"]
  if not isinstance(eid,str) or not eid or eid in elements or not isinstance(ids,list) or len(ids)!=4 or len(set(ids))!=4 or any(x not in nodes for x in ids) or element["material_region_id"] not in regions or element["orientation"]!="positive" or element["reference_volume_unit"]!="m^3":raise ConformingMeshContractError("element differs")
  signature=tuple(sorted(ids))
  if signature in tet_sets:raise ConformingMeshContractError("duplicate element differs")
  elements.add(eid);tet_sets.add(signature);x0,x1,x2,x3=[refs[x] for x in ids];volume=det3(sub(x1,x0),sub(x2,x0),sub(x3,x0))/6.
  if not math.isfinite(volume) or volume<=1e-15:raise ConformingMeshContractError("reference element is degenerate or inverted")
  volumes[eid]=volume;density=float(regions[element["material_region_id"]]["density_kg_m3"])
  for nid in ids:assembled[nid]+=density*volume/4.
  for face in oriented_faces(ids):face_records[tuple(sorted(face))].append((eid,face))
 if any(len(records)>2 for records in face_records.values()):raise ConformingMeshContractError("nonmanifold face differs")
 interior=[records for records in face_records.values() if len(records)==2]
 if not interior or any(not opposite(records[0][1],records[1][1]) for records in interior):raise ConformingMeshContractError("shared face orientation differs")
 adjacency={eid:set() for eid in elements}
 for records in interior:a,b=records[0][0],records[1][0];adjacency[a].add(b);adjacency[b].add(a)
 seen=set();stack=[next(iter(elements))]
 while stack:
  eid=stack.pop()
  if eid in seen:continue
  seen.add(eid);stack.extend(adjacency[eid]-seen)
 if seen!=elements:raise ConformingMeshContractError("mesh connectivity differs")
 tolerance=lambda expected:max(1e-12,1e-12*abs(expected))
 if any(abs(declared_mass[n]-assembled[n])>tolerance(assembled[n]) for n in nodes):raise ConformingMeshContractError("assembled lumped mass differs")
 fixed=value["boundary_conditions"]
 if not isinstance(fixed,list) or len(set(fixed))!=len(fixed) or any(x not in nodes for x in fixed):raise ConformingMeshContractError("boundary condition differs")
 forces=value["external_forces"]
 if not isinstance(forces,list):raise ConformingMeshContractError("external forces differ")
 force_nodes=set();net=[0.,0.,0.]
 for force in forces:
  exact(force,{"node_id","force_n"},"external force")
  if force["node_id"] not in nodes or force["node_id"] in force_nodes:raise ConformingMeshContractError("external force identity differs")
  force_nodes.add(force["node_id"]);fv=vec3(force["force_n"],"external force")
  for i in range(3):net[i]+=fv[i]
 boundary=sum(1 for records in face_records.values() if len(records)==1);total_volume=sum(volumes.values());total_mass=sum(declared_mass.values())
 out={"schema":"worldmodel.dimensioned-conforming-tetrahedral-mesh-receipt.v1","status":"valid_analytical_fixture_mesh","mesh_id":value["mesh_id"],"input_sha256":hashlib.sha256(raw).hexdigest(),"node_count":len(nodes),"element_count":len(elements),"material_region_count":len(regions),"reference_volume_m3":total_volume,"element_reference_volumes_m3":volumes,"total_mass_kg":total_mass,"assembled_nodal_mass_kg":assembled,"interior_face_count":len(interior),"boundary_face_count":boundary,"connected_component_count":1,"fixed_node_count":len(fixed),"external_force_count":len(forces),"net_external_force_n":net,"maximum_nodal_speed_m_s":maximum_speed,"si_dimensions_verified":True,"positive_orientation_verified":True,"manifold_topology_verified":True,"shared_face_orientation_verified":True,"connected_mesh_verified":True,"assembled_mass_consistency_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["mesh_contract_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
