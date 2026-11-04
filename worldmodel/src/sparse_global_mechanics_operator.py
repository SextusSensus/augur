from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical
from src.global_tetrahedral_mechanics_assembly import GlobalAssemblyError,compile_global_tetrahedral_assembly

GATE3_EVIDENCE="92c1fbf805e6950e5d2d2f4153d57dc0981ab1f95eb05d98d6e02b7f4223e42e"
class SparseGlobalOperatorError(ValueError):pass
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.tetrahedral-interface-patch-test-evidence.v1" or value.get("gate")!=3 or value.get("status")!="pass" or stored!=GATE3_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise SparseGlobalOperatorError("Gate 3 evidence differs")
 return value
def _csr(matrix:np.ndarray,tolerance:float=1e-10)->dict[str,Any]:
 rows,cols=matrix.shape;row_ptr=[0];indices=[];values=[]
 for i in range(rows):
  for j in range(cols):
   value=float(matrix[i,j])
   if abs(value)>tolerance:indices.append(j);values.append(value)
  row_ptr.append(len(indices))
 out={"format":"csr-v1","shape":[rows,cols],"zero_tolerance":tolerance,"row_ptr":row_ptr,"column_indices":indices,"values":values,"nnz":len(values)};out["operator_sha256"]=hashlib.sha256(canonical(out)).hexdigest();return out
def _dense(csr:dict[str,Any])->np.ndarray:
 out=np.zeros(csr["shape"])
 for i in range(csr["shape"][0]):
  for k in range(csr["row_ptr"][i],csr["row_ptr"][i+1]):out[i,csr["column_indices"][k]]=csr["values"][k]
 return out

def compile_sparse_global_mechanics_operator(gate1_path:Path,gate3_path:Path,mesh_path:Path,rest_request_path:Path)->dict[str,Any]:
 gate3=_evidence(gate3_path)
 try:assembly=compile_global_tetrahedral_assembly(gate1_path,mesh_path,rest_request_path)
 except (GlobalAssemblyError,OSError,ValueError) as exc:raise SparseGlobalOperatorError(str(exc)) from exc
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));request=json.loads(rest_request_path.read_text(encoding="utf-8"));nodes=assembly["node_ids"]
 if request["request_id"]!="round646-two-element-rest-operator" or any(np.linalg.norm(np.asarray(request["current_positions_m"][n])-np.asarray(next(x["reference_position_m"] for x in mesh["nodes"] if x["node_id"]==n)))>1e-14 for n in nodes):raise SparseGlobalOperatorError("rest-state request differs")
 k=np.asarray(assembly["consistent_energy_hessian_n_m"],dtype=np.float64);ml=np.asarray(assembly["lumped_mass_matrix_kg"],dtype=np.float64);mc=np.asarray(assembly["consistent_mass_matrix_kg"],dtype=np.float64);force=np.asarray(assembly["restoring_internal_force_n"],dtype=np.float64);ndof=len(k)
 kcsr=_csr(k);mlcsr=_csr(ml);mccsr=_csr(mc);kr=_dense(kcsr);mlr=_dense(mlcsr);mcr=_dense(mccsr)
 allowed=set()
 for element in mesh["elements"]:
  for a in element["node_ids"]:
   for b in element["node_ids"]:allowed.add((nodes.index(a),nodes.index(b)))
 forbidden=[]
 for i in range(ndof):
  for j in range(ndof):
   if abs(k[i,j])>1e-10 and (i//3,j//3) not in allowed:forbidden.append([i,j])
 positions=np.asarray([request["current_positions_m"][n] for n in nodes],dtype=np.float64);nodal_mass=np.diag(ml)[::3];center=np.sum(positions*nodal_mass[:,None],axis=0)/np.sum(nodal_mass);modes=[];labels=[]
 for axis in range(3):mode=np.zeros(ndof);mode[axis::3]=1.;modes.append(mode);labels.append("translation_"+"xyz"[axis])
 for axis in np.eye(3):modes.append(np.concatenate([np.cross(axis,p-center) for p in positions]));labels.append("rotation_"+"xyz"[len(labels)-3])
 mode_residuals=[float(np.linalg.norm(k@mode)) for mode in modes];eigenvalues=np.linalg.eigvalsh(.5*(k+k.T));spectral_scale=max(1.,float(np.max(np.abs(eigenvalues))));rank_tolerance=1e-9*spectral_scale;rank=int(np.sum(eigenvalues>rank_tolerance));nullity=ndof-rank
 vectors=[np.linspace(-.7,.9,ndof),np.sin(np.arange(ndof)+.25),np.cos(np.arange(ndof)*.7)];matvec_error=max(float(np.max(np.abs(k@v-_dense(kcsr)@v))) for v in vectors)
 permutation=list(reversed(range(len(nodes))));dof_permutation=[3*i+a for i in permutation for a in range(3)];kp=k[np.ix_(dof_permutation,dof_permutation)];pcsr=_csr(kp);permutation_error=float(np.max(np.abs(_dense(pcsr)-kp)))
 scale=max(1.,float(np.linalg.norm(k,ord="fro")))
 if np.linalg.norm(force)>1e-9 or np.max(np.abs(kr-k))>1e-9 or np.max(np.abs(mlr-ml))>1e-12 or np.max(np.abs(mcr-mc))>1e-12 or forbidden or max(mode_residuals)>1e-8*scale or rank!=9 or nullity!=6 or eigenvalues[6]<=rank_tolerance or matvec_error>1e-10 or permutation_error>1e-10:raise SparseGlobalOperatorError("sparse equilibrium or rigid-mode verification differs")
 out={"schema":"worldmodel.sparse-global-mechanics-operator-receipt.v1","status":"sparse_equilibrium_and_rigid_modes_verified","gate3_evidence_identity":GATE3_EVIDENCE,"interface_patch_receipt_id":gate3["interface_patch_receipt_id"],"rest_assembly_receipt_id":assembly["global_assembly_receipt_id"],"mesh_contract_receipt_id":assembly["mesh_contract_receipt_id"],"node_ids":nodes,"global_dof_order":assembly["global_dof_order"],"dof_count":ndof,"stiffness_csr":kcsr,"lumped_mass_csr":mlcsr,"consistent_mass_csr":mccsr,"topological_forbidden_nonzero_count":len(forbidden),"rest_internal_force_norm_n":float(np.linalg.norm(force)),"stiffness_symmetry_residual_n_m":float(np.linalg.norm(k-k.T,ord="fro")),"rigid_mode_labels":labels,"rigid_mode_residuals_n_m":mode_residuals,"stiffness_eigenvalues_n_m":[float(x) for x in eigenvalues],"rank_tolerance_n_m":rank_tolerance,"stiffness_rank":rank,"stiffness_nullity":nullity,"minimum_positive_eigenvalue_n_m":float(eigenvalues[6]),"consistent_mass_minimum_eigenvalue_kg":float(np.min(np.linalg.eigvalsh(mc))),"sparse_dense_matvec_max_error":matvec_error,"permutation_covariance_max_error":permutation_error,"deterministic_row_major_columns_verified":True,"equilibrium_verified":True,"six_rigid_modes_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["sparse_operator_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
