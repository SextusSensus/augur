from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import NonlocalTetrahedralChainError,canonical,compile_nonlocal_tetrahedral_chain
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 predecessor=ROOT/"data/round-646-packaging-regression-seal-evidence.json";mesh_path=ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json";mesh=json.loads(mesh_path.read_text())
 def rejected(value=mesh,pred=predecessor):
  with tempfile.TemporaryDirectory(prefix="wm647-g1-reject-") as temporary:
   path=Path(temporary)/"mesh.json";path.write_bytes(canonical(value))
   try:compile_nonlocal_tetrahedral_chain(pred,path)
   except (NonlocalTetrahedralChainError,OSError,ValueError):return True
   return False
 receipt=compile_nonlocal_tetrahedral_chain(predecessor,mesh_path)
 check("round646_seal_lineage_bound",receipt["predecessor_evidence_identity"]=="424fdb3b35ce1dcdce54c65d3af3f9db9e4e91a42d1b3a67f9b8372749189cd2")
 check("dimensioned_contract_verified",receipt["schema"]=="worldmodel.nonlocal-tetrahedral-chain-contract.v1" and receipt["status"]=="nonlocal_chain_verified")
 check("seven_nodes_four_elements_verified",receipt["node_count"]==7 and receipt["element_count"]==4)
 check("all_positive_reference_volumes",all(v>0 for v in receipt["element_reference_volume_m3"].values()))
 check("connected_chain_verified",receipt["connected_component_count"]==1)
 check("three_shared_faces_verified",receipt["interior_face_count"]==3)
 check("ten_boundary_faces_verified",receipt["boundary_face_count"]==10)
 check("manifold_coherent_orientation_verified",receipt["manifold_verified"] and receipt["coherent_shared_face_orientation_verified"])
 check("nonincident_terminal_pair_bound",receipt["required_nonlocal_pair_id"]=="n0-terminal-face")
 check("two_edge_topological_separation",receipt["minimum_graph_distance_edges"]==2 and set(receipt["vertex_to_face_node_graph_distance_edges"].values())=={2})
 check("one_ring_exclusion_cleared",receipt["nonlocal_pair_admissible"] and receipt["excluded_graph_distance_edges"]==1)
 check("density_volume_mass_conserved",abs(receipt["total_mass_kg"]-1000*receipt["total_reference_volume_m3"])<1e-9)
 check("deterministic_receipt",compile_nonlocal_tetrahedral_chain(predecessor,mesh_path)["nonlocal_chain_receipt_id"]==receipt["nonlocal_chain_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g1-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_nonlocal_tetrahedral_chain_contract.py"),"--predecessor",str(predecessor),"--mesh",str(mesh_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["nonlocal_chain_receipt_id"]==receipt["nonlocal_chain_receipt_id"])
  bad=copy.deepcopy(mesh);bad["elements"][3]["node_ids"][2],bad["elements"][3]["node_ids"][3]=bad["elements"][3]["node_ids"][3],bad["elements"][3]["node_ids"][2];duplicate=copy.deepcopy(mesh);duplicate["elements"][3]["node_ids"]=["n0","n1","n2","n3"];pair=copy.deepcopy(mesh);pair["required_nonlocal_pairs"][0]["face_node_ids"]=["n1","n2","n3"];check("orientation_manifold_and_local_pair_attacks_rejected",rejected(bad) and rejected(duplicate) and rejected(pair))
  authority=copy.deepcopy(mesh);authority["authority"]["physical_execution_authorized"]=True;pred_value=json.loads(predecessor.read_text());pred_value["evidence_identity"]="0"*64;pred_path=root/"predecessor.json";pred_path.write_bytes(canonical(pred_value));check("authority_and_predecessor_attacks_rejected",rejected(authority) and rejected(mesh,pred_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.nonlocal-tetrahedral-chain-contract-evidence.v1","round":647,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"nonlocal_chain_receipt_id":receipt["nonlocal_chain_receipt_id"],"predecessor_evidence_identity":receipt["predecessor_evidence_identity"],"node_count":7,"element_count":4,"minimum_graph_distance_edges":2,"repository_fixture_only":True,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-nonlocal-tetrahedral-chain-contract-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
