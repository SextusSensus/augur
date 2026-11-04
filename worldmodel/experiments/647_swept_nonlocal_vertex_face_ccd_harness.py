from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.swept_nonlocal_vertex_face_ccd import SweptNonlocalCCDError,compile_swept_nonlocal_ccd
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate2=ROOT/"data/round-647-nonlocal-vertex-triangle-closest-point-evidence.json";mesh=ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json";query_path=ROOT/"examples/round647_nonlocal_self_contact/swept-nonlocal-ccd-query.json";query=json.loads(query_path.read_text())
 def compile_value(value=query,evidence=gate2):
  with tempfile.TemporaryDirectory(prefix="wm647-g3-value-") as temporary:
   path=Path(temporary)/"query.json";path.write_bytes(canonical(value));return compile_swept_nonlocal_ccd(evidence,mesh,path)
 def rejected(value=query,evidence=gate2):
  try:compile_value(value,evidence)
  except (SweptNonlocalCCDError,OSError,ValueError):return True
  return False
 receipt=compile_swept_nonlocal_ccd(gate2,mesh,query_path);toi=receipt["time_of_impact"]
 check("gate2_lineage_bound",receipt["gate2_evidence_identity"]=="162f817ea05de9c6186383d389162a8c4e97c67f82d808803f86f7e8322b79ad")
 check("swept_ccd_contract_verified",receipt["schema"]=="worldmodel.swept-nonlocal-vertex-face-ccd.v1" and receipt["status"]=="earliest_contact_certified")
 check("separated_start_and_crossed_end",receipt["start_gap_m"]>0 and receipt["end_gap_m"]<0)
 check("interior_barycentrics_persist",min(receipt["start_barycentric_coordinates"]+receipt["end_barycentric_coordinates"])>0 and max(abs(a-b) for a,b in zip(receipt["start_barycentric_coordinates"],receipt["end_barycentric_coordinates"]))<1e-12)
 check("affine_monotone_distance_proved",receipt["distance_is_affine_and_monotone"] and receipt["relative_normal_closing_speed_m_s"]>4.99)
 check("earliest_toi_fraction_verified",abs(toi["fraction"]-0.90272059936781)<1e-13 and abs(toi["time_s"]-0.0090272059936781)<1e-15)
 check("conservative_bracket_verified",toi["lower_gap_m"]>0 and toi["upper_gap_m"]<0 and toi["bracket_width_s"]<=2.1e-14)
 check("no_earlier_contact_certified",receipt["no_earlier_contact_certificate"] is True)
 check("swept_element_orientations_positive",receipt["minimum_swept_element_volume_m3"]>.019 and len(receipt["swept_element_endpoint_volume_m3"])==4)
 near=copy.deepcopy(query);near["contact_thickness_m"]=.02;near["expected_outcome"]="no_collision";near_receipt=compile_value(near);check("near_miss_certified",near_receipt["status"]=="no_contact_certified" and near_receipt["time_of_impact"] is None)
 receding=copy.deepcopy(near);receding["start_position_m"],receding["end_position_m"]=copy.deepcopy(query["end_position_m"]),copy.deepcopy(query["start_position_m"]);receding_receipt=compile_value(receding);check("receding_motion_certified_no_contact",receding_receipt["status"]=="no_contact_certified" and receding_receipt["relative_normal_closing_speed_m_s"]<0)
 transformed=copy.deepcopy(query);transform=lambda p:[-p[1]+.7,p[0]-.4,p[2]+.2];transformed["start_position_m"]={n:transform(p) for n,p in query["start_position_m"].items()};transformed["end_position_m"]={n:transform(p) for n,p in query["end_position_m"].items()};rotated=compile_value(transformed);check("proper_rigid_motion_covariance",abs(rotated["time_of_impact"]["time_s"]-toi["time_s"])<1e-15 and abs(rotated["relative_normal_closing_speed_m_s"]-receipt["relative_normal_closing_speed_m_s"])<1e-13)
 check("deterministic_receipt",compile_swept_nonlocal_ccd(gate2,mesh,query_path)["swept_ccd_receipt_id"]==receipt["swept_ccd_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g3-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_swept_nonlocal_vertex_face_ccd.py"),"--gate2",str(gate2),"--mesh",str(mesh),"--query",str(query_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["swept_ccd_receipt_id"]==receipt["swept_ccd_receipt_id"])
  nonrigid=copy.deepcopy(query);nonrigid["end_position_m"]["n4"][0]+=.01;inverted=copy.deepcopy(query);inverted["end_position_m"]["n6"]=[0,0,0];duration=copy.deepcopy(query);duration["duration_s"]=-.01;pair=copy.deepcopy(query);pair["pair"]["face_node_ids"]=["n1","n2","n3"];check("nonrigid_inversion_time_and_pair_attacks_rejected",rejected(nonrigid) and rejected(inverted) and rejected(duration) and rejected(pair))
  authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True;gate_value=json.loads(gate2.read_text());gate_value["evidence_identity"]="0"*64;gate_path=root/"gate2.json";gate_path.write_bytes(canonical(gate_value));check("authority_and_lineage_attacks_rejected",rejected(authority) and rejected(query,gate_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.swept-nonlocal-vertex-face-ccd-evidence.v1","round":647,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"swept_ccd_receipt_id":receipt["swept_ccd_receipt_id"],"gate2_evidence_identity":receipt["gate2_evidence_identity"],"contact_thickness_m":receipt["contact_thickness_m"],"time_of_impact_s":toi["time_s"],"time_of_impact_bracket_width_s":toi["bracket_width_s"],"relative_normal_closing_speed_m_s":receipt["relative_normal_closing_speed_m_s"],"minimum_swept_element_volume_m3":receipt["minimum_swept_element_volume_m3"],"near_miss_verified":True,"receding_motion_verified":True,"repository_fixture_only":True,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-swept-nonlocal-vertex-face-ccd-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
