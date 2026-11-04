from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
AUTHORITY={"state_validation_permitted":True,"dynamics_execution_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class DeformableStateContractError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise DeformableStateContractError(label+" fields differ")
 return v
def finite(v:Any,label:str)->float:
 if not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v):raise DeformableStateContractError(label+" differs")
 return float(v)
def vec3(v:Any,label:str)->list[float]:
 if not isinstance(v,list) or len(v)!=3:raise DeformableStateContractError(label+" differs")
 return [finite(x,label) for x in v]
def sub(a:list[float],b:list[float])->list[float]:return [a[i]-b[i] for i in range(3)]
def det3(a:list[float],b:list[float],c:list[float])->float:return a[0]*(b[1]*c[2]-b[2]*c[1])-b[0]*(a[1]*c[2]-a[2]*c[1])+c[0]*(a[1]*b[2]-a[2]*b[1])
def compile_deformable_state_contract(path:Path)->dict[str,Any]:
 raw=path.read_bytes();value=json.loads(raw);exact(value,{"schema","state_id","frame","time","nodes","tetrahedron","material","boundary_conditions","external_forces","authority"},"deformable state")
 if value["schema"]!="worldmodel.dimensioned-tetrahedral-state.v1" or not isinstance(value["state_id"],str) or not value["state_id"] or value["frame"]!={"frame_id":"world","handedness":"right","position_unit":"m","velocity_unit":"m/s","force_unit":"N","mass_unit":"kg","time_unit":"s"} or value["authority"]!=AUTHORITY:raise DeformableStateContractError("state boundary differs")
 exact(value["time"],{"tick","seconds"},"time")
 if not isinstance(value["time"]["tick"],int) or value["time"]["tick"]<0 or finite(value["time"]["seconds"],"time")<0:raise DeformableStateContractError("time differs")
 if not isinstance(value["nodes"],list) or len(value["nodes"])!=4:raise DeformableStateContractError("node count differs")
 nodes={};refs={};total_mass=0.;maximum_speed=0.
 for node in value["nodes"]:
  exact(node,{"node_id","reference_position_m","position_m","velocity_m_s","mass_kg"},"node");node_id=node["node_id"]
  if not isinstance(node_id,str) or not node_id or node_id in nodes:raise DeformableStateContractError("node identity differs")
  ref=vec3(node["reference_position_m"],"reference position");position=vec3(node["position_m"],"position");velocity=vec3(node["velocity_m_s"],"velocity");mass=finite(node["mass_kg"],"mass")
  if mass<=0:raise DeformableStateContractError("mass differs")
  nodes[node_id]=node;refs[node_id]=ref;total_mass+=mass;maximum_speed=max(maximum_speed,math.sqrt(sum(x*x for x in velocity)))
 tet=exact(value["tetrahedron"],{"element_id","node_ids","orientation","reference_volume_unit"},"tetrahedron")
 if not isinstance(tet["element_id"],str) or not tet["element_id"] or tet["node_ids"]!=list(nodes) or tet["orientation"]!="positive" or tet["reference_volume_unit"]!="m^3":raise DeformableStateContractError("tetrahedron topology differs")
 x0,x1,x2,x3=[refs[x] for x in tet["node_ids"]];signed_volume=det3(sub(x1,x0),sub(x2,x0),sub(x3,x0))/6.
 if not math.isfinite(signed_volume) or signed_volume<=1e-15:raise DeformableStateContractError("reference tetrahedron is degenerate or inverted")
 material=exact(value["material"],{"model","density_kg_m3","young_modulus_pa","poisson_ratio","parameter_source"},"material");density=finite(material["density_kg_m3"],"density");young=finite(material["young_modulus_pa"],"Young modulus");nu=finite(material["poisson_ratio"],"Poisson ratio")
 if material["model"]!="isotropic_hyperelastic" or density<=0 or young<=0 or not (-1.<nu<.5) or material["parameter_source"]!="declared_fixture":raise DeformableStateContractError("material differs")
 expected_mass=density*signed_volume
 if abs(total_mass-expected_mass)>max(1e-12,1e-12*expected_mass) or any(abs(float(node["mass_kg"])-expected_mass/4.)>max(1e-12,1e-12*expected_mass) for node in value["nodes"]):raise DeformableStateContractError("lumped mass differs")
 fixed=value["boundary_conditions"]
 if not isinstance(fixed,list) or len(set(fixed))!=len(fixed) or any(x not in nodes for x in fixed):raise DeformableStateContractError("boundary condition differs")
 forces=value["external_forces"]
 if not isinstance(forces,list):raise DeformableStateContractError("external forces differ")
 force_nodes=set();net_force=[0.,0.,0.]
 for force in forces:
  exact(force,{"node_id","force_n"},"external force")
  if force["node_id"] not in nodes or force["node_id"] in force_nodes:raise DeformableStateContractError("external force identity differs")
  force_nodes.add(force["node_id"]);fv=vec3(force["force_n"],"external force")
  for i in range(3):net_force[i]+=fv[i]
 mu=young/(2.*(1.+nu));lam=young*nu/((1.+nu)*(1.-2.*nu));bulk=young/(3.*(1.-2.*nu))
 out={"schema":"worldmodel.dimensioned-tetrahedral-state-receipt.v1","status":"valid_analytical_fixture_state","state_id":value["state_id"],"input_sha256":hashlib.sha256(raw).hexdigest(),"node_count":4,"element_count":1,"reference_signed_volume_m3":signed_volume,"reference_volume_m3":signed_volume,"density_kg_m3":density,"total_mass_kg":total_mass,"expected_mass_kg":expected_mass,"young_modulus_pa":young,"poisson_ratio":nu,"lame_lambda_pa":lam,"lame_mu_pa":mu,"bulk_modulus_pa":bulk,"fixed_node_count":len(fixed),"external_force_count":len(forces),"net_external_force_n":net_force,"maximum_nodal_speed_m_s":maximum_speed,"si_dimensions_verified":True,"positive_orientation_verified":True,"mass_consistency_verified":True,"material_admissibility_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["state_contract_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
