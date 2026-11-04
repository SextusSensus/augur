from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.tetrahedral_interface_patch_test import InterfacePatchTestError,compile_tetrahedral_interface_patch_test

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json";gate2=ROOT/"data/round-646-global-tetrahedral-mechanics-assembly-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/global-assembly-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g3-") as temporary:
  root=Path(temporary);request_path=root/"request.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v,g2=gate2):write(v);return compile_tetrahedral_interface_patch_test(gate1,g2,mesh,request_path)
  def rejected(v,g2=gate2):
   try:run(v,g2)
   except (InterfacePatchTestError,OSError,ValueError):return True
   return False
  receipt=run(base)
  check("gate2_assembly_lineage_bound",receipt["gate2_evidence_identity"]=="61ebf36ec16ee76d0ac156d118e750efc78231d3c89369a5bd6c1b14cf337114" and receipt["global_assembly_receipt_id"]=="2ed29f596907ffb66036508f5a9058f9ee26f3e03f4df40a97e091292a157936")
  check("unique_shared_face_identified",receipt["shared_face_node_ids"]==["n1","n2","n3"] and receipt["shared_face_incident_element_ids"]==["e0","e1"])
  check("shared_nodal_positions_continuous",receipt["shared_position_residual_m"]==0.)
  check("shared_barycentric_interpolation_continuous",receipt["shared_barycentric_residual_m"]<1e-14)
  check("uniform_deformation_gradient_verified",receipt["deformation_gradient_residual"]<1e-14)
  check("uniform_positive_jacobian_verified",receipt["jacobian_residual"]<1e-14)
  check("uniform_first_piola_stress_verified",receipt["first_piola_stress_residual_pa"]<1e-8)
  check("uniform_energy_density_verified",receipt["energy_density_residual_j_m3"]<1e-9)
  check("internal_face_traction_cancels",receipt["interior_traction_cancellation_residual_n"]<1e-8)
  check("boundary_traction_matches_internal_gradient",receipt["boundary_patch_residual_max_n"]<1e-8)
  check("weak_form_patch_residual_small",receipt["boundary_patch_residual_norm_n"]<1e-8)
  check("boundary_resultant_and_moment_balance",np.linalg.norm(receipt["boundary_resultant_n"])<1e-8 and np.linalg.norm(receipt["boundary_resultant_moment_n_m"])<1e-8)
  check("global_affine_map_reconstructed",receipt["affine_reconstruction_residual_m"]<1e-14 and np.max(np.abs(np.asarray(receipt["affine_map"])-np.asarray([[1.15,.08,0.],[-.03,.86,.04],[.02,0.,1.09]])))<1e-14)
  check("proper_rotation_covariance_verified",receipt["rotation_covariance_residual"]<1e-8)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_tetrahedral_interface_patch_test.py"),"--gate1-evidence",str(gate1),"--gate2-evidence",str(gate2),"--mesh",str(mesh),"--request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["interface_patch_receipt_id"]==receipt["interface_patch_receipt_id"] and run(base)["interface_patch_receipt_id"]==receipt["interface_patch_receipt_id"])
  fake=root/"gate2.json";fv=json.loads(gate2.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["current_positions_m"]["n4"][0]+=.1;b=rejected(changed);changed=copy.deepcopy(base);changed["current_positions_m"]["n3"]=[0.,0.,0.];c=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["dynamics_execution_permitted"]=True;d=rejected(changed);check("lineage_nonaffine_inversion_authority_attacks_rejected",a and b and c and d)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.tetrahedral-interface-patch-test-evidence.v1","round":646,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"interface_patch_receipt_id":receipt["interface_patch_receipt_id"],"gate2_evidence_identity":receipt["gate2_evidence_identity"],"global_assembly_receipt_id":receipt["global_assembly_receipt_id"],"shared_face_node_ids":receipt["shared_face_node_ids"],"deformation_gradient_residual":receipt["deformation_gradient_residual"],"first_piola_stress_residual_pa":receipt["first_piola_stress_residual_pa"],"interior_traction_cancellation_residual_n":receipt["interior_traction_cancellation_residual_n"],"boundary_patch_residual_max_n":receipt["boundary_patch_residual_max_n"],"affine_reconstruction_residual_m":receipt["affine_reconstruction_residual_m"],"rotation_covariance_residual":receipt["rotation_covariance_residual"],"continuity_verified":True,"affine_patch_test_verified":True,"weak_form_equilibrium_verified":True,"repository_fixture_only":True,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-tetrahedral-interface-patch-test-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
