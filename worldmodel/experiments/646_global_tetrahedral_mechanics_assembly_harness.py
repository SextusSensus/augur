from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.global_tetrahedral_mechanics_assembly import GlobalAssemblyError,compile_global_tetrahedral_assembly

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/global-assembly-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g2-") as temporary:
  root=Path(temporary);request_path=root/"request.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v):write(v);return compile_global_tetrahedral_assembly(gate1,mesh,request_path)
  def rejected(v,evidence=gate1):
   write(v)
   try:compile_global_tetrahedral_assembly(evidence,mesh,request_path)
   except (GlobalAssemblyError,OSError,ValueError):return True
   return False
  receipt=run(base);gradient=np.asarray(receipt["potential_energy_gradient_n"]);force=np.asarray(receipt["restoring_internal_force_n"]);tangent=np.asarray(receipt["consistent_energy_hessian_n_m"]);lumped=np.asarray(receipt["lumped_mass_matrix_kg"]);consistent=np.asarray(receipt["consistent_mass_matrix_kg"])
  check("gate1_mesh_lineage_bound",receipt["gate1_evidence_identity"]=="a90cfabb3bd41d8f0c63f3787225d076243e3790f02f32b14a853d0ce2545022" and receipt["mesh_contract_receipt_id"]=="1a84a118d9e313fff406a599f325959f3b90b5c5c06f51636ed077c041aa579a")
  check("canonical_global_dof_order_verified",receipt["dof_count"]==15 and receipt["global_dof_order"][:4]==["n0.x","n0.y","n0.z","n1.x"])
  check("element_scatter_maps_verified",receipt["element_receipts"][0]["global_dof_indices"]==list(range(12)) and receipt["element_receipts"][1]["global_dof_indices"]==list(range(3,15)))
  check("element_volume_and_orientation_preserved",[x["reference_volume_m3"] for x in receipt["element_receipts"]]==[1/6,1/3] and min(x["jacobian_determinant"] for x in receipt["element_receipts"])>0.)
  check("lumped_mass_assembly_verified",receipt["total_physical_mass_kg"]==300. and np.diag(lumped)[::3].tolist()==[25.,75.,75.,75.,50.])
  check("consistent_mass_symmetry_positive_verified",np.max(np.abs(consistent-consistent.T))<1e-12 and np.min(np.linalg.eigvalsh(consistent))>0.)
  check("consistent_mass_partition_of_unity_verified",np.max(np.abs(consistent.sum(axis=1)-np.diag(lumped)))<1e-12 and abs(np.sum(consistent)/3.-300.)<1e-12)
  check("deformation_energy_and_force_nonzero",receipt["total_strain_energy_j"]>1. and np.linalg.norm(force)>1.)
  check("global_force_and_moment_balance",receipt["net_internal_force_norm_n"]<1e-8 and receipt["net_internal_moment_norm_n_m"]<1e-8)
  check("global_tangent_symmetric",np.max(np.abs(tangent-tangent.T))<1e-7)
  check("three_global_translation_null_modes",max(receipt["translation_null_residuals_n_m"])<1e-7)
  scattered=np.zeros(15)
  for element in receipt["element_receipts"]:
   local=np.asarray(element["potential_energy_gradient_n"]).reshape(-1)
   for i,dof in enumerate(element["global_dof_indices"]):scattered[dof]+=local[i]
  check("element_to_global_force_scatter_exact",np.max(np.abs(scattered-gradient))<1e-12)
  eps=1e-6;fd_gradient=np.zeros(15);fd_tangent=np.zeros((15,15));node_ids=receipt["node_ids"]
  for dof in range(15):
   nid=node_ids[dof//3];axis=dof%3;plus=copy.deepcopy(base);minus=copy.deepcopy(base);plus["current_positions_m"][nid][axis]+=eps;minus["current_positions_m"][nid][axis]-=eps;rp=run(plus);rm=run(minus);fd_gradient[dof]=(rp["total_strain_energy_j"]-rm["total_strain_energy_j"])/(2*eps);fd_tangent[:,dof]=(np.asarray(rp["potential_energy_gradient_n"])-np.asarray(rm["potential_energy_gradient_n"]))/(2*eps)
  gradient_error=float(np.max(np.abs(fd_gradient-gradient)));tangent_error=float(np.max(np.abs(fd_tangent-tangent)))
  check("global_force_is_total_energy_gradient",gradient_error<2e-4*max(1.,np.max(np.abs(gradient))))
  check("global_tangent_is_force_jacobian",tangent_error<3e-4*max(1.,np.max(np.abs(tangent))))
  write(base);out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_global_tetrahedral_mechanics_assembly.py"),"--gate1-evidence",str(gate1),"--mesh",str(mesh),"--request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["global_assembly_receipt_id"]==receipt["global_assembly_receipt_id"] and run(base)["global_assembly_receipt_id"]==receipt["global_assembly_receipt_id"])
  fake=root/"gate1.json";fv=json.loads(gate1.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["current_positions_m"]["n4"]=[0.,0.,0.];b=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["physical_execution_authorized"]=True;c=rejected(changed);changed=copy.deepcopy(base);changed["mass_models"].reverse();d=rejected(changed);check("lineage_inversion_authority_contract_attacks_rejected",a and b and c and d)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.global-tetrahedral-mechanics-assembly-evidence.v1","round":646,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"global_assembly_receipt_id":receipt["global_assembly_receipt_id"],"gate1_evidence_identity":receipt["gate1_evidence_identity"],"mesh_contract_receipt_id":receipt["mesh_contract_receipt_id"],"node_count":receipt["node_count"],"element_count":receipt["element_count"],"dof_count":receipt["dof_count"],"total_physical_mass_kg":receipt["total_physical_mass_kg"],"total_strain_energy_j":receipt["total_strain_energy_j"],"global_force_norm_n":float(np.linalg.norm(force)),"energy_gradient_max_error_n":gradient_error,"consistent_tangent_max_error_n_m":tangent_error,"force_balance_verified":True,"moment_balance_verified":True,"mass_assembly_verified":True,"repository_fixture_only":True,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-global-tetrahedral-mechanics-assembly-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
