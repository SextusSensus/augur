from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.sparse_global_mechanics_operator import SparseGlobalOperatorError,compile_sparse_global_mechanics_operator

def dense(csr):
 out=np.zeros(csr["shape"])
 for i in range(csr["shape"][0]):
  for k in range(csr["row_ptr"][i],csr["row_ptr"][i+1]):out[i,csr["column_indices"][k]]=csr["values"][k]
 return out
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json";gate3=ROOT/"data/round-646-tetrahedral-interface-patch-test-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/rest-assembly-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g4-") as temporary:
  root=Path(temporary);request_path=root/"rest.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v,g3=gate3):write(v);return compile_sparse_global_mechanics_operator(gate1,g3,mesh,request_path)
  def rejected(v,g3=gate3):
   try:run(v,g3)
   except (SparseGlobalOperatorError,OSError,ValueError):return True
   return False
  receipt=run(base);kcsr=receipt["stiffness_csr"];mlcsr=receipt["lumped_mass_csr"];mccsr=receipt["consistent_mass_csr"]
  check("gate3_patch_lineage_bound",receipt["gate3_evidence_identity"]=="92c1fbf805e6950e5d2d2f4153d57dc0981ab1f95eb05d98d6e02b7f4223e42e" and receipt["interface_patch_receipt_id"]=="74d65bc3bc5eb6f780079f6a2258c661c6946b03dcec663951f761ca5900847f")
  check("canonical_fifteen_dof_order_preserved",receipt["dof_count"]==15 and receipt["global_dof_order"][-3:]==["n4.x","n4.y","n4.z"])
  valid=True
  for csr in (kcsr,mlcsr,mccsr):
   valid&=csr["row_ptr"][0]==0 and csr["row_ptr"][-1]==csr["nnz"]==len(csr["values"])==len(csr["column_indices"])
   valid&=all(csr["column_indices"][csr["row_ptr"][i]:csr["row_ptr"][i+1]]==sorted(csr["column_indices"][csr["row_ptr"][i]:csr["row_ptr"][i+1]]) for i in range(15))
  check("csr_well_formed_row_major_and_sorted",valid and receipt["deterministic_row_major_columns_verified"])
  k=dense(kcsr);check("sparse_stiffness_symmetric_reconstruction",np.max(np.abs(k-k.T))<1e-9 and kcsr["nnz"]>0)
  ml=dense(mlcsr);mc=dense(mccsr);check("sparse_mass_reconstruction_and_total",np.trace(ml)/3.==300. and abs(np.sum(mc)/3.-300.)<1e-12)
  check("topology_forbids_nonadjacent_coupling",receipt["topological_forbidden_nonzero_count"]==0 and np.max(np.abs(k[:3,12:15]))==0.)
  check("rest_equilibrium_force_zero",receipt["equilibrium_verified"] and receipt["rest_internal_force_norm_n"]<1e-9)
  check("global_stiffness_symmetry_verified",receipt["stiffness_symmetry_residual_n_m"]<1e-8)
  check("six_rigid_mode_residuals_verified",receipt["six_rigid_modes_verified"] and len(receipt["rigid_mode_residuals_n_m"])==6 and max(receipt["rigid_mode_residuals_n_m"])<1e-7)
  check("free_mesh_rank_and_nullity_verified",receipt["stiffness_rank"]==9 and receipt["stiffness_nullity"]==6)
  eigen=np.asarray(receipt["stiffness_eigenvalues_n_m"]);check("positive_deformation_spectrum_verified",np.max(np.abs(eigen[:6]))<receipt["rank_tolerance_n_m"] and receipt["minimum_positive_eigenvalue_n_m"]>receipt["rank_tolerance_n_m"])
  check("consistent_mass_spd_verified",receipt["consistent_mass_minimum_eigenvalue_kg"]>0.)
  check("sparse_dense_matvec_parity",receipt["sparse_dense_matvec_max_error"]<1e-12)
  check("node_permutation_covariance_verified",receipt["permutation_covariance_max_error"]<1e-12)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_sparse_global_mechanics_operator.py"),"--gate1-evidence",str(gate1),"--gate3-evidence",str(gate3),"--mesh",str(mesh),"--rest-request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["sparse_operator_receipt_id"]==receipt["sparse_operator_receipt_id"] and run(base)["sparse_operator_receipt_id"]==receipt["sparse_operator_receipt_id"])
  fake=root/"gate3.json";fv=json.loads(gate3.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["current_positions_m"]["n4"][0]+=.01;b=rejected(changed);changed=copy.deepcopy(base);changed["request_id"]="wrong";c=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["hardware_dispatch_permitted"]=True;d=rejected(changed);check("lineage_nonrest_contract_authority_attacks_rejected",a and b and c and d)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.sparse-global-mechanics-operator-evidence.v1","round":646,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"sparse_operator_receipt_id":receipt["sparse_operator_receipt_id"],"gate3_evidence_identity":receipt["gate3_evidence_identity"],"rest_assembly_receipt_id":receipt["rest_assembly_receipt_id"],"dof_count":receipt["dof_count"],"stiffness_nnz":kcsr["nnz"],"lumped_mass_nnz":mlcsr["nnz"],"consistent_mass_nnz":mccsr["nnz"],"stiffness_rank":receipt["stiffness_rank"],"stiffness_nullity":receipt["stiffness_nullity"],"minimum_positive_eigenvalue_n_m":receipt["minimum_positive_eigenvalue_n_m"],"maximum_rigid_mode_residual_n_m":max(receipt["rigid_mode_residuals_n_m"]),"rest_internal_force_norm_n":receipt["rest_internal_force_norm_n"],"sparse_dense_matvec_max_error":receipt["sparse_dense_matvec_max_error"],"permutation_covariance_max_error":receipt["permutation_covariance_max_error"],"equilibrium_verified":True,"six_rigid_modes_verified":True,"repository_fixture_only":True,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-sparse-global-mechanics-operator-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
