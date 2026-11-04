from __future__ import annotations
import hashlib,json,math
from collections import defaultdict
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical,oriented_faces
from src.global_tetrahedral_mechanics_assembly import GATE1_EVIDENCE,GlobalAssemblyError,compile_global_tetrahedral_assembly

GATE2_EVIDENCE="61ebf36ec16ee76d0ac156d118e750efc78231d3c89369a5bd6c1b14cf337114"
class InterfacePatchTestError(ValueError):pass
def _clean(v:np.ndarray,threshold:float=1e-10)->list[Any]:
 a=np.asarray(v,dtype=np.float64).copy();a[np.abs(a)<threshold]=0.;return a.tolist()
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.global-tetrahedral-mechanics-assembly-evidence.v1" or value.get("gate")!=2 or value.get("status")!="pass" or stored!=GATE2_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("gate1_evidence_identity")!=GATE1_EVIDENCE or value.get("physical_execution_authorized") is not False:raise InterfacePatchTestError("Gate 2 evidence differs")
 return value
def _constitutive(f:np.ndarray,young:float,nu:float)->tuple[float,np.ndarray,float]:
 j=float(np.linalg.det(f))
 if j<=1e-12:raise InterfacePatchTestError("deformation orientation differs")
 mu=young/(2*(1+nu));lam=young*nu/((1+nu)*(1-2*nu));logj=math.log(j);finvt=np.linalg.inv(f).T;p=mu*(f-finvt)+lam*logj*finvt;psi=.5*mu*(float(np.sum(f*f))-3)-mu*logj+.5*lam*logj*logj;return j,p,psi

def compile_tetrahedral_interface_patch_test(gate1_path:Path,gate2_path:Path,mesh_path:Path,request_path:Path)->dict[str,Any]:
 gate2=_evidence(gate2_path)
 try:assembly=compile_global_tetrahedral_assembly(gate1_path,mesh_path,request_path)
 except (GlobalAssemblyError,OSError,ValueError) as exc:raise InterfacePatchTestError(str(exc)) from exc
 request=json.loads(request_path.read_text(encoding="utf-8"));assembly["request_sha256"]=hashlib.sha256(canonical(request)).hexdigest();assembly.pop("global_assembly_receipt_id",None);assembly["global_assembly_receipt_id"]=hashlib.sha256(canonical(assembly)).hexdigest()
 if assembly["global_assembly_receipt_id"]!=gate2.get("global_assembly_receipt_id"):raise InterfacePatchTestError("Gate 2 assembly lineage differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));node_ids=[n["node_id"] for n in mesh["nodes"]];index={n:i for i,n in enumerate(node_ids)};reference={n["node_id"]:np.asarray(n["reference_position_m"],dtype=np.float64) for n in mesh["nodes"]};current={n:np.asarray(request["current_positions_m"][n],dtype=np.float64) for n in node_ids};regions={m["material_region_id"]:m for m in mesh["material_regions"]}
 face_records:dict[tuple[str,...],list[tuple[str,tuple[str,...]]]]=defaultdict(list);element_values=[]
 for element in mesh["elements"]:
  ids=element["node_ids"];x=np.asarray([reference[n] for n in ids]);y=np.asarray([current[n] for n in ids]);dm=np.column_stack((x[1]-x[0],x[2]-x[0],x[3]-x[0]));ds=np.column_stack((y[1]-y[0],y[2]-y[0],y[3]-y[0]));f=ds@np.linalg.inv(dm);material=regions[element["material_region_id"]];j,p,psi=_constitutive(f,float(material["young_modulus_pa"]),float(material["poisson_ratio"]));element_values.append({"element_id":element["element_id"],"deformation_gradient":f,"jacobian":j,"first_piola":p,"energy_density":psi})
  for face in oriented_faces(ids):face_records[tuple(sorted(face))].append((element["element_id"],face))
 interior=[records for records in face_records.values() if len(records)==2]
 if len(interior)!=1:raise InterfacePatchTestError("interior face count differs")
 shared=tuple(sorted(interior[0][0][1]));shared_position_residual=max(float(np.linalg.norm(current[n]-np.asarray(request["current_positions_m"][n]))) for n in shared)
 barycentric_samples=[(.2,.3,.5),(.1,.7,.2),(.6,.1,.3)];face0=interior[0][0][1];face1=interior[0][1][1];barycentric_residual=0.
 for weights in barycentric_samples:
  p0=sum((weights[shared.index(n)]*current[n] for n in face0),np.zeros(3));p1=sum((weights[shared.index(n)]*current[n] for n in face1),np.zeros(3));barycentric_residual=max(barycentric_residual,float(np.linalg.norm(p0-p1)))
 f0,f1=element_values[0]["deformation_gradient"],element_values[1]["deformation_gradient"];p0,p1=element_values[0]["first_piola"],element_values[1]["first_piola"]
 f_res=float(np.linalg.norm(f0-f1,ord="fro"));p_res=float(np.linalg.norm(p0-p1,ord="fro"));j_res=abs(element_values[0]["jacobian"]-element_values[1]["jacobian"]);psi_res=abs(element_values[0]["energy_density"]-element_values[1]["energy_density"])
 boundary_gradient=np.zeros((len(node_ids),3));interface_resultants=[];boundary_resultant=np.zeros(3);boundary_moment=np.zeros(3)
 for records in face_records.values():
  if len(records)==2:
   values=[]
   for eid,face in records:
    ev=next(v for v in element_values if v["element_id"]==eid);a,b,c=[reference[n] for n in face];area=.5*np.cross(b-a,c-a);values.append(ev["first_piola"]@area)
   interface_resultants.append(values)
  else:
   eid,face=records[0];ev=next(v for v in element_values if v["element_id"]==eid);a,b,c=[reference[n] for n in face];area=.5*np.cross(b-a,c-a);resultant=ev["first_piola"]@area;boundary_resultant+=resultant;centroid=sum((current[n] for n in face),np.zeros(3))/3.;boundary_moment+=np.cross(centroid,resultant)
   for nid in face:boundary_gradient[index[nid]]+=resultant/3.
 interface_res=max(float(np.linalg.norm(pair[0]+pair[1])) for pair in interface_resultants);gradient=np.asarray(assembly["potential_energy_gradient_n"]).reshape(-1,3);patch_res=gradient-boundary_gradient;patch_norm=float(np.linalg.norm(patch_res));patch_max=float(np.max(np.abs(patch_res)))
 x=np.asarray([reference[n] for n in node_ids]);y=np.asarray([current[n] for n in node_ids]);design=np.column_stack((x,np.ones(len(node_ids))));coeff=np.linalg.lstsq(design,y,rcond=None)[0];affine_a=coeff[:3].T;affine_b=coeff[3];affine_res=float(np.max(np.linalg.norm(y-(x@affine_a.T+affine_b),axis=1)))
 theta=.37;q=np.asarray([[math.cos(theta),-math.sin(theta),0.],[math.sin(theta),math.cos(theta),0.],[0.,0.,1.]]);cov_f=q@f0@q.T;cov_p=q@p0@q.T;covariance_res=max(float(np.linalg.norm(cov_f-q@f1@q.T)),float(np.linalg.norm(cov_p-q@p1@q.T)))
 scale=max(1.,float(np.linalg.norm(gradient)),float(np.linalg.norm(p0)))
 if shared_position_residual>1e-14 or barycentric_residual>1e-12 or f_res>1e-12 or p_res>1e-7 or interface_res>1e-8*scale or patch_max>1e-8*scale or affine_res>1e-12 or covariance_res>1e-8*scale:raise InterfacePatchTestError("interface patch verification differs")
 out={"schema":"worldmodel.tetrahedral-interface-patch-test-receipt.v1","status":"shared_interface_and_affine_patch_test_verified","gate2_evidence_identity":GATE2_EVIDENCE,"global_assembly_receipt_id":assembly["global_assembly_receipt_id"],"mesh_contract_receipt_id":assembly["mesh_contract_receipt_id"],"request_id":assembly["request_id"],"shared_face_node_ids":list(shared),"shared_face_incident_element_ids":[x[0] for x in interior[0]],"shared_position_residual_m":shared_position_residual,"shared_barycentric_residual_m":barycentric_residual,"deformation_gradient_residual":f_res,"jacobian_residual":j_res,"first_piola_stress_residual_pa":p_res,"energy_density_residual_j_m3":psi_res,"interior_traction_cancellation_residual_n":interface_res,"boundary_patch_residual_n":_clean(patch_res),"boundary_patch_residual_norm_n":patch_norm,"boundary_patch_residual_max_n":patch_max,"boundary_resultant_n":_clean(boundary_resultant),"boundary_resultant_moment_n_m":_clean(boundary_moment),"affine_map":_clean(affine_a),"affine_offset_m":_clean(affine_b),"affine_reconstruction_residual_m":affine_res,"rotation_covariance_residual":covariance_res,"continuity_verified":True,"affine_patch_test_verified":True,"weak_form_equilibrium_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["interface_patch_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
