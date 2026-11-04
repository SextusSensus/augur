from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.self_contact_topology_exclusion import SelfContactTopologyError,compile_self_contact_topology_exclusion

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate6=ROOT/"data/round-646-boundary-face-friction-quadrature-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/self-contact-topology-query.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g7-") as temporary:
  root=Path(temporary);query_path=root/"query.json"
  def write(v):query_path.write_bytes(canonical(v))
  def run(v,g6=gate6):write(v);return compile_self_contact_topology_exclusion(g6,mesh,query_path)
  def rejected(v,g6=gate6):
   try:run(v,g6)
   except (SelfContactTopologyError,OSError,ValueError):return True
   return False
  receipt=run(base);witnesses=receipt["pair_witnesses"]
  check("gate6_surface_lineage_bound",receipt["gate6_evidence_identity"]=="8be7960d4be537aa464485f212343e128d4f980788b8904da9082849822bd123")
  check("positive_folded_element_orientation_verified",receipt["positive_current_orientation_verified"])
  check("complete_boundary_face_extraction",receipt["boundary_face_count"]==6)
  check("complete_boundary_vertex_extraction",receipt["boundary_vertex_count"]==5)
  check("ordered_vertex_face_product_enumerated",receipt["ordered_vertex_face_pair_count"]==30 and len(witnesses)==30)
  check("incident_feature_pairs_excluded",receipt["incident_exclusion_verified"] and receipt["incident_pair_count"]==18)
  check("nonincident_feature_pairs_accounted",receipt["nonincident_pair_count"]==12)
  check("one_ring_adjacency_excluded",receipt["one_ring_exclusion_verified"] and receipt["one_ring_excluded_pair_count"]==12)
  check("raw_geometric_proximity_detected",receipt["raw_proximity_candidate_count"]==3 and abs(receipt["minimum_nonincident_distance_m"]-.4)<1e-15)
  check("raw_candidates_not_promoted_through_topology",receipt["accepted_self_contact_pair_count"]==0 and receipt["accepted_pair_ids"]==[])
  check("canonical_pair_duplicate_suppression",receipt["duplicate_suppression_verified"] and receipt["duplicate_pair_count"]==0)
  check("closest_face_barycentric_witnesses_valid",receipt["maximum_barycentric_partition_residual"]<1e-14 and all(min(w.get("face_barycentric_coordinates",[0.]))>=-1e-14 for w in witnesses))
  positions={n:np.asarray(p) for n,p in base["current_positions_m"].items()};distance_ok=True
  for w in witnesses:
   if "closest_point_m" in w:distance_ok&=abs(np.linalg.norm(positions[w["vertex_id"]]-np.asarray(w["closest_point_m"]))-w["distance_m"])<1e-14
  check("closest_point_distance_witnesses_reconstruct",distance_ok)
  check("traversal_invariance_and_rotation_covariance",receipt["reversed_traversal_classification_equal"] and receipt["rotation_distance_covariance_max_error_m"]<1e-14)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_self_contact_topology_exclusion.py"),"--gate6-evidence",str(gate6),"--mesh",str(mesh),"--query",str(query_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["self_contact_topology_receipt_id"]==receipt["self_contact_topology_receipt_id"] and run(base)["self_contact_topology_receipt_id"]==receipt["self_contact_topology_receipt_id"])
  fake=root/"gate6.json";fv=json.loads(gate6.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["current_positions_m"]["n4"]=[.2,.2,.2];b=rejected(changed);changed=copy.deepcopy(base);changed["proximity_threshold_m"]=0.;c=rejected(changed);changed=copy.deepcopy(base);changed["topology_exclusion"]="none";d=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["physical_execution_authorized"]=True;e=rejected(changed);check("lineage_inversion_threshold_topology_authority_attacks_rejected",a and b and c and d and e)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.self-contact-topology-exclusion-evidence.v1","round":646,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"self_contact_topology_receipt_id":receipt["self_contact_topology_receipt_id"],"gate6_evidence_identity":receipt["gate6_evidence_identity"],"boundary_face_count":receipt["boundary_face_count"],"ordered_vertex_face_pair_count":receipt["ordered_vertex_face_pair_count"],"incident_pair_count":receipt["incident_pair_count"],"nonincident_pair_count":receipt["nonincident_pair_count"],"one_ring_excluded_pair_count":receipt["one_ring_excluded_pair_count"],"raw_proximity_candidate_count":receipt["raw_proximity_candidate_count"],"accepted_self_contact_pair_count":receipt["accepted_self_contact_pair_count"],"minimum_nonincident_distance_m":receipt["minimum_nonincident_distance_m"],"duplicate_pair_count":receipt["duplicate_pair_count"],"rotation_distance_covariance_max_error_m":receipt["rotation_distance_covariance_max_error_m"],"incident_exclusion_verified":True,"one_ring_exclusion_verified":True,"duplicate_suppression_verified":True,"repository_fixture_only":True,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-self-contact-topology-exclusion-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
