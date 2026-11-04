"""Dimensionally scaled polyhedral Coulomb force-closure and wrench-resistance certificate."""
from __future__ import annotations
import hashlib,json,math
from typing import Any
import numpy as np
from scipy.optimize import linprog
from .contracts import ContractValidationError

def _bytes(value:Any)->bytes:return (json.dumps(value,separators=(",",":"),sort_keys=True)+"\n").encode()
def certify_polyhedral_force_closure(object_com_world,contact_points_world,inward_normals_world,tangent_directions_world,friction_coefficients,normal_force_caps_n,characteristic_length_m,external_wrenches_world,cone_sides:int=8,tolerance:float=1e-9)->dict[str,Any]:
 com=np.asarray(object_com_world,float);points=np.asarray(contact_points_world,float);normals=np.asarray(inward_normals_world,float);tangents=np.asarray(tangent_directions_world,float);mu=np.asarray(friction_coefficients,float);caps=np.asarray(normal_force_caps_n,float);external=np.asarray(external_wrenches_world,float)
 n=len(points)
 if com.shape!=(3,) or points.shape!=(n,3) or normals.shape!=(n,3) or tangents.shape!=(n,3) or mu.shape!=(n,) or caps.shape!=(n,) or external.ndim!=2 or external.shape[1:]!=(6,) or n<2:raise ContractValidationError("force-closure dimensions differ")
 if not all(np.isfinite(x).all() for x in (com,points,normals,tangents,mu,caps,external)) or np.any(mu<0) or np.any(caps<=0) or not math.isfinite(characteristic_length_m) or characteristic_length_m<=0 or not math.isfinite(tolerance) or tolerance<=0 or isinstance(cone_sides,bool) or not isinstance(cone_sides,int) or cone_sides<4 or cone_sides>64 or cone_sides%2:raise ContractValidationError("force-closure values invalid")
 if not np.allclose(np.linalg.norm(normals,axis=1),1,rtol=0,atol=1e-10) or not np.allclose(np.linalg.norm(tangents,axis=1),1,rtol=0,atol=1e-10) or not np.allclose(np.sum(normals*tangents,axis=1),0,rtol=0,atol=1e-10):raise ContractValidationError("contact frames are not orthonormal")
 columns=[];contact_indices=[]
 for i in range(n):
  bitangent=np.cross(normals[i],tangents[i]);bitangent/=np.linalg.norm(bitangent);lever=points[i]-com
  for k in range(cone_sides):
   theta=2*math.pi*k/cone_sides;force=normals[i]+mu[i]*(math.cos(theta)*tangents[i]+math.sin(theta)*bitangent);columns.append(np.r_[force,np.cross(lever,force)/characteristic_length_m]);contact_indices.append(i)
 wrench=np.asarray(columns,float).T;m=wrench.shape[1];rank=int(np.linalg.matrix_rank(wrench,tol=tolerance));c=np.r_[np.zeros(m),-1.0];aeq=np.zeros((7,m+1));aeq[:6,:m]=wrench;aeq[6,:m]=1;beq=np.r_[np.zeros(6),1.0];aub=np.zeros((m,m+1));aub[np.arange(m),np.arange(m)]=-1;aub[:,-1]=1
 closure=linprog(c,A_ub=aub,b_ub=np.zeros(m),A_eq=aeq,b_eq=beq,bounds=[(0,None)]*(m+1),method="highs");margin=float(closure.x[-1]) if closure.success else 0.0;force_closure=bool(closure.success and rank==6 and margin>tolerance)
 scenarios=[];all_resisted=True
 for index,wrench_world in enumerate(external):
  scaled=wrench_world.copy();scaled[3:]/=characteristic_length_m;c2=np.r_[np.zeros(m),1.0];aeq2=np.zeros((6,m+1));aeq2[:,:m]=wrench;aub2=np.zeros((n,m+1))
  for i in range(n):aub2[i,np.flatnonzero(np.asarray(contact_indices)==i)]=1;aub2[i,-1]=-caps[i]
  solution=linprog(c2,A_ub=aub2,b_ub=np.zeros(n),A_eq=aeq2,b_eq=-scaled,bounds=[(0,None)]*(m+1),method="highs");util=float(solution.x[-1]) if solution.success else math.inf;resisted=bool(solution.success and util<=1+tolerance);all_resisted=all_resisted and resisted;scenarios.append({"scenario_index":index,"external_wrench_world":wrench_world.tolist(),"feasible":bool(solution.success),"maximum_contact_cap_utilization":util if math.isfinite(util) else None,"reserve_fraction":max(0.0,1.0-util) if math.isfinite(util) else 0.0,"resisted":resisted})
 scientific={"schema_version":"worldmodel-polyhedral-force-closure/1.0","contact_count":n,"cone_sides":cone_sides,"primitive_wrench_count":m,"characteristic_length_m":float(characteristic_length_m),"wrench_rank":rank,"positive_span_margin":margin,"force_closure":force_closure,"external_wrench_scenarios":scenarios,"all_external_wrenches_resisted":all_resisted,"grasp_stable":force_closure and all_resisted,"discretization":{"kind":"inscribed regular polyhedral Coulomb cone","exact_coulomb_cone":False,"certificate_applies_to_discretized_cone":True},"authority":{"attachment_authorized":False,"hardware_approved":False,"execution_authorized":False}}
 certificate_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];return {**scientific,"certificate_id":certificate_id}
__all__=["certify_polyhedral_force_closure"]
