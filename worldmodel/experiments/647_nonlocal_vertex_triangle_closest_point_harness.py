from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.nonlocal_vertex_triangle_closest_point import NonlocalClosestPointError,closest_point_triangle,compile_nonlocal_closest_points
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-647-nonlocal-tetrahedral-chain-contract-evidence.json";mesh=ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json";query_path=ROOT/"examples/round647_nonlocal_self_contact/folded-nonlocal-query.json";query=json.loads(query_path.read_text())
 def compile_value(value=query,evidence=gate1):
  with tempfile.TemporaryDirectory(prefix="wm647-g2-value-") as temporary:
   path=Path(temporary)/"query.json";path.write_bytes(canonical(value));return compile_nonlocal_closest_points(evidence,mesh,path)
 def rejected(value=query,evidence=gate1):
  try:compile_value(value,evidence)
  except (NonlocalClosestPointError,OSError,ValueError):return True
  return False
 receipt=compile_nonlocal_closest_points(gate1,mesh,query_path);pair=receipt["required_pair"]
 check("gate1_lineage_bound",receipt["gate1_evidence_identity"]=="7f7e1512f421f23ee6d0aaf308d792b4a256a79da3b6d30b60617e883abf6133")
 check("folded_query_contract_verified",receipt["schema"]=="worldmodel.nonlocal-vertex-triangle-closest-point.v1" and receipt["status"]=="nonlocal_closest_points_verified")
 check("all_current_tetrahedra_positive",receipt["minimum_current_element_volume_m3"]>0.02 and len(receipt["current_element_volume_m3"])==4)
 check("ten_boundary_faces_enumerated",receipt["boundary_face_count"]==10)
 check("two_topology_admissible_pairs_enumerated",receipt["topology_admissible_pair_count"]==2)
 check("exactly_one_proximity_candidate",receipt["proximity_candidate_count"]==1)
 check("required_nonlocal_pair_selected",pair["vertex_node_id"]=="n0" and pair["face_node_ids"]==["n4","n5","n6"] and set(pair["topological_distance_edges"].values())=={2})
 check("interior_face_witness_verified",pair["feature_region"]=="face" and min(pair["barycentric_coordinates"])>0)
 check("barycentric_partition_verified",abs(sum(pair["barycentric_coordinates"])-1)<1e-14 and pair["reconstruction_residual_m"]<1e-14)
 check("distance_threshold_verified",0<pair["distance_m"]<.05 and abs(pair["distance_m"]-0.025136029968390438)<1e-14)
 # Exercise every Voronoi feature branch independently of the frozen folded query.
 a=[0.,0.,0.];b=[1.,0.,0.];c=[0.,1.,0.];regions=[closest_point_triangle(p,a,b,c)[2] for p in [[-.1,-.1,0],[1.1,-.1,0],[-.1,1.1,0],[.5,-.1,0],[-.1,.5,0],[.6,.6,0],[.2,.2,.3]]]
 check("all_seven_voronoi_regions_classified",set(regions)=={"vertex_0","vertex_1","vertex_2","edge_01","edge_02","edge_12","face"})
 transformed=copy.deepcopy(query);rotation=lambda p:[-p[1]+.3,p[0]-.2,p[2]+.4];transformed["current_position_m"]={n:rotation(p) for n,p in query["current_position_m"].items()};rotated=compile_value(transformed);rotated_pair=rotated["required_pair"]
 check("proper_rigid_motion_covariance",abs(rotated_pair["distance_m"]-pair["distance_m"])<1e-14 and max(abs(x-y) for x,y in zip(rotated_pair["barycentric_coordinates"],pair["barycentric_coordinates"]))<1e-14 and max(abs(x-y) for x,y in zip(rotated_pair["closest_point_m"],rotation(pair["closest_point_m"])))<1e-14)
 check("deterministic_receipt",compile_nonlocal_closest_points(gate1,mesh,query_path)["closest_point_receipt_id"]==receipt["closest_point_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g2-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_nonlocal_vertex_triangle_closest_points.py"),"--gate1",str(gate1),"--mesh",str(mesh),"--query",str(query_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["closest_point_receipt_id"]==receipt["closest_point_receipt_id"])
  inverted=copy.deepcopy(query);inverted["current_position_m"]["n6"]=[0,0,0];degenerate=copy.deepcopy(query);degenerate["current_position_m"]["n6"]=degenerate["current_position_m"]["n5"];threshold=copy.deepcopy(query);threshold["candidate_distance_m"]=.01;local=copy.deepcopy(query);local["required_pair"]["face_node_ids"]=["n1","n2","n3"];check("inversion_degeneracy_threshold_and_local_pair_rejected",rejected(inverted) and rejected(degenerate) and rejected(threshold) and rejected(local))
  authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True;nonfinite=copy.deepcopy(query);nonfinite["current_position_m"]["n6"][0]=float("nan");gate_value=json.loads(gate1.read_text());gate_value["evidence_identity"]="0"*64;gate_path=root/"gate1.json";gate_path.write_bytes(canonical(gate_value));check("authority_nonfinite_and_lineage_attacks_rejected",rejected(authority) and rejected(nonfinite) and rejected(query,gate_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.nonlocal-vertex-triangle-closest-point-evidence.v1","round":647,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"closest_point_receipt_id":receipt["closest_point_receipt_id"],"gate1_evidence_identity":receipt["gate1_evidence_identity"],"topology_admissible_pair_count":2,"proximity_candidate_count":1,"required_pair_distance_m":pair["distance_m"],"required_pair_barycentric_coordinates":pair["barycentric_coordinates"],"maximum_reconstruction_residual_m":receipt["maximum_reconstruction_residual_m"],"repository_fixture_only":True,"collision_response_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-nonlocal-vertex-triangle-closest-point-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
