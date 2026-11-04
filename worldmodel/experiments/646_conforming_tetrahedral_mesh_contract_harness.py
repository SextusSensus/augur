from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import ConformingMeshContractError,canonical,compile_conforming_mesh_contract
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 mesh=json.loads((ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g1-") as temporary:
  root=Path(temporary);path=root/"mesh.json"
  def write(value):path.write_bytes(canonical(value))
  def rejected(value):
   write(value)
   try:compile_conforming_mesh_contract(path)
   except (ConformingMeshContractError,OSError,ValueError):return True
   return False
  write(mesh);receipt=compile_conforming_mesh_contract(path)
  check("si_dimension_contract_verified",receipt["si_dimensions_verified"])
  check("positive_element_volumes_derived",receipt["positive_orientation_verified"] and receipt["element_reference_volumes_m3"]=={"e0":1/6,"e1":1/3})
  check("global_volume_and_mass_assembled",abs(receipt["reference_volume_m3"]-.5)<1e-15 and receipt["total_mass_kg"]==300.)
  check("shared_face_manifold_verified",receipt["manifold_topology_verified"] and receipt["interior_face_count"]==1 and receipt["boundary_face_count"]==6)
  check("coherent_shared_face_orientation_verified",receipt["shared_face_orientation_verified"])
  check("connected_element_adjacency_verified",receipt["connected_mesh_verified"] and receipt["connected_component_count"]==1)
  check("assembled_nodal_mass_verified",receipt["assembled_mass_consistency_verified"] and receipt["assembled_nodal_mass_kg"]=={"n0":25.,"n1":75.,"n2":75.,"n3":75.,"n4":50.})
  check("boundary_load_and_authority_bound",receipt["fixed_node_count"]==1 and receipt["net_external_force_n"]==[0.,0.,-9.81] and not receipt["physical_execution_authorized"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_conforming_tetrahedral_mesh_contract.py"),"--mesh",str(path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["mesh_contract_receipt_id"]==receipt["mesh_contract_receipt_id"])
  changed=copy.deepcopy(mesh);changed["elements"][1]["element_id"]="e0";check("duplicate_element_identity_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["elements"][1]["node_ids"]=["n1","n3","n2","n4"];check("inverted_element_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["elements"].append(copy.deepcopy(changed["elements"][0]));changed["elements"][-1]["element_id"]="e2";check("duplicate_topology_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["elements"].append({"element_id":"e2","node_ids":["n1","n3","n2","n4"],"material_region_id":"soft","orientation":"positive","reference_volume_unit":"m^3"});check("nonmanifold_or_inverted_adjacency_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["nodes"][1]["mass_kg"]=74.;check("assembled_mass_mismatch_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["material_regions"][0]["poisson_ratio"]=.5;check("inadmissible_material_rejected",rejected(changed))
  changed=copy.deepcopy(mesh);changed["authority"]["hardware_dispatch_permitted"]=True;check("authority_escalation_rejected",rejected(changed))
  write(mesh);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.conforming-tetrahedral-mesh-contract-evidence.v1","round":646,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"mesh_contract_receipt_id":receipt["mesh_contract_receipt_id"],"node_count":receipt["node_count"],"element_count":receipt["element_count"],"reference_volume_m3":receipt["reference_volume_m3"],"total_mass_kg":receipt["total_mass_kg"],"interior_face_count":receipt["interior_face_count"],"boundary_face_count":receipt["boundary_face_count"],"repository_fixture_only":True,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
