from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,ConformingMeshContractError,canonical,compile_conforming_mesh_contract

GATE1_EVIDENCE="a90cfabb3bd41d8f0c63f3787225d076243e3790f02f32b14a853d0ce2545022"
class GlobalAssemblyError(ValueError):pass
def _clean(v:np.ndarray,threshold:float=1e-10)->list[Any]:
 a=np.asarray(v,dtype=np.float64).copy();a[np.abs(a)<threshold]=0.;return a.tolist()
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.conforming-tetrahedral-mesh-contract-evidence.v1" or value.get("gate")!=1 or value.get("status")!="pass" or stored!=GATE1_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise GlobalAssemblyError("Gate 1 evidence differs")
 return value
def _vec3(value:Any,label:str)->np.ndarray:
 if not isinstance(value,list) or len(value)!=3 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in value):raise GlobalAssemblyError(label+" differs")
 return np.asarray(value,dtype=np.float64)

def compile_global_tetrahedral_assembly(gate1_path:Path,mesh_path:Path,request_path:Path)->dict[str,Any]:
 evidence=_evidence(gate1_path)
 try:mesh_receipt=compile_conforming_mesh_contract(mesh_path)
 except (ConformingMeshContractError,OSError,ValueError) as exc:raise GlobalAssemblyError(str(exc)) from exc
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));mesh_receipt["input_sha256"]=hashlib.sha256(canonical(mesh)).hexdigest();mesh_receipt.pop("mesh_contract_receipt_id",None);mesh_receipt["mesh_contract_receipt_id"]=hashlib.sha256(canonical(mesh_receipt)).hexdigest()
 if mesh_receipt["mesh_contract_receipt_id"]!=evidence.get("mesh_contract_receipt_id"):raise GlobalAssemblyError("mesh lineage differs")
 request_raw=request_path.read_bytes();request=json.loads(request_raw)
 required={"schema","request_id","gate1_evidence_identity","mesh_contract_receipt_id","current_positions_m","mass_models","constitutive_model","authority"}
 if not isinstance(request,dict) or set(request)!=required or request["schema"]!="worldmodel.global-tetrahedral-assembly-request.v1" or not isinstance(request["request_id"],str) or not request["request_id"] or request["gate1_evidence_identity"]!=GATE1_EVIDENCE or request["mesh_contract_receipt_id"]!=mesh_receipt["mesh_contract_receipt_id"] or request["mass_models"]!=["lumped","consistent"] or request["constitutive_model"]!="compressible_isotropic_neo_hookean" or request["authority"]!=AUTHORITY:raise GlobalAssemblyError("assembly request differs")
 node_ids=[n["node_id"] for n in mesh["nodes"]];positions=request["current_positions_m"]
 if not isinstance(positions,dict) or list(positions)!=node_ids:raise GlobalAssemblyError("current position identity/order differs")
 current={nid:_vec3(positions[nid],"current position") for nid in node_ids};reference={n["node_id"]:np.asarray(n["reference_position_m"],dtype=np.float64) for n in mesh["nodes"]};index={nid:i for i,nid in enumerate(node_ids)};ndof=3*len(node_ids)
 regions={m["material_region_id"]:m for m in mesh["material_regions"]};gradient=np.zeros(ndof);tangent=np.zeros((ndof,ndof));lumped=np.zeros((ndof,ndof));consistent=np.zeros((ndof,ndof));energy=0.;element_receipts=[]
 for element in mesh["elements"]:
  ids=element["node_ids"];x=np.asarray([reference[n] for n in ids]);y=np.asarray([current[n] for n in ids]);dm=np.column_stack((x[1]-x[0],x[2]-x[0],x[3]-x[0]));inv_dm=np.linalg.inv(dm);volume=float(np.linalg.det(dm))/6.
  ds=np.column_stack((y[1]-y[0],y[2]-y[0],y[3]-y[0]));f=ds@inv_dm;j=float(np.linalg.det(f))
  if not math.isfinite(j) or j<=1e-12:raise GlobalAssemblyError("current element is degenerate or inverted")
  material=regions[element["material_region_id"]];rho=float(material["density_kg_m3"]);young=float(material["young_modulus_pa"]);nu=float(material["poisson_ratio"]);mu=young/(2*(1+nu));lam=young*nu/((1+nu)*(1-2*nu));logj=math.log(j);finvt=np.linalg.inv(f).T;p=mu*(f-finvt)+lam*logj*finvt;psi=.5*mu*(float(np.sum(f*f))-3)-mu*logj+.5*lam*logj*logj
  if psi< -1e-9 or not math.isfinite(psi):raise GlobalAssemblyError("element energy differs")
  shape=np.vstack((-np.sum(inv_dm,axis=0),inv_dm));local_gradient=np.asarray([volume*(p@g) for g in shape]);local_tangent=np.zeros((12,12))
  for a in range(4):
   for b in range(4):
    for i in range(3):
     for k in range(3):
      total=0.
      for q in range(3):
       for ell in range(3):
        elasticity=mu*(1. if i==k and q==ell else 0.)+lam*finvt[i,q]*finvt[k,ell]+(mu-lam*logj)*finvt[i,ell]*finvt[k,q]
        total+=shape[a,q]*elasticity*shape[b,ell]
      local_tangent[3*a+i,3*b+k]=volume*total
  dofs=[3*index[n]+axis for n in ids for axis in range(3)]
  for a,ga in enumerate(dofs):
   gradient[ga]+=local_gradient.reshape(-1)[a]
   for b,gb in enumerate(dofs):tangent[ga,gb]+=local_tangent[a,b]
  for a,nid_a in enumerate(ids):
   for axis in range(3):lumped[3*index[nid_a]+axis,3*index[nid_a]+axis]+=rho*volume/4.
   for b,nid_b in enumerate(ids):
    coefficient=rho*volume*(2. if a==b else 1.)/20.
    for axis in range(3):consistent[3*index[nid_a]+axis,3*index[nid_b]+axis]+=coefficient
  energy+=volume*psi;element_receipts.append({"element_id":element["element_id"],"node_ids":ids,"global_dof_indices":dofs,"reference_volume_m3":volume,"jacobian_determinant":j,"strain_energy_j":volume*psi,"potential_energy_gradient_n":_clean(local_gradient),"consistent_energy_hessian_n_m":_clean(local_tangent)})
 scale=max(1.,float(np.linalg.norm(gradient)),float(np.linalg.norm(tangent)));force=-gradient;net=force.reshape(-1,3).sum(axis=0);moment=sum((np.cross(current[n],force[3*index[n]:3*index[n]+3]) for n in node_ids),np.zeros(3));sym=float(np.linalg.norm(tangent-tangent.T,ord="fro"));row_mass=np.sum(consistent,axis=1)
 translations=[]
 for axis in range(3):mode=np.zeros(ndof);mode[axis::3]=1.;translations.append(float(np.linalg.norm(tangent@mode)))
 if sym>1e-9*scale or np.linalg.norm(net)>1e-9*scale or np.linalg.norm(moment)>1e-9*scale or max(translations)>1e-9*scale or np.max(np.abs(row_mass-np.diag(lumped)))>1e-10:raise GlobalAssemblyError("global assembly verification differs")
 out={"schema":"worldmodel.global-tetrahedral-mechanics-assembly-receipt.v1","status":"global_mass_force_tangent_assembly_verified","gate1_evidence_identity":GATE1_EVIDENCE,"mesh_contract_receipt_id":mesh_receipt["mesh_contract_receipt_id"],"request_id":request["request_id"],"request_sha256":hashlib.sha256(request_raw).hexdigest(),"node_ids":node_ids,"global_dof_order":[f"{nid}.{axis}" for nid in node_ids for axis in ("x","y","z")],"node_count":len(node_ids),"element_count":len(element_receipts),"dof_count":ndof,"element_receipts":element_receipts,"total_strain_energy_j":energy,"potential_energy_gradient_n":_clean(gradient),"restoring_internal_force_n":_clean(force),"consistent_energy_hessian_n_m":_clean(tangent),"restoring_force_tangent_n_m":_clean(-tangent),"lumped_mass_matrix_kg":_clean(lumped),"consistent_mass_matrix_kg":_clean(consistent),"consistent_mass_row_sums_kg":_clean(row_mass),"total_physical_mass_kg":float(np.trace(lumped)/3.),"net_internal_force_n":_clean(net),"net_internal_force_norm_n":float(np.linalg.norm(net)),"net_internal_moment_n_m":_clean(moment),"net_internal_moment_norm_n_m":float(np.linalg.norm(moment)),"tangent_symmetry_residual_n_m":sym,"translation_null_residuals_n_m":translations,"assembly_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["global_assembly_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
