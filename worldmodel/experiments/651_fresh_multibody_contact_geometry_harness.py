from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_multibody_contact_geometry import FreshContactGeometryError,compile_fresh_contact_geometry
from src.nonlocal_tetrahedral_chain_contract import canonical
FG1=ROOT/"data/round-651-fresh-multibody-state-reconciliation-evidence.json";SEAL=ROOT/"data/round-650-packaging-regression-seal-evidence.json";G3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";G2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";G1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";D=ROOT/"examples/round650_embodied_action_planning";A=D/"actuator-action.json";EQ=D/"action-conditioned-event-query.json";TQ=D/"action-conditioned-coupled-transition-query.json";R=ROOT/"examples/round651_fresh_state_revalidation";RQ=R/"fresh-observation-reconciliation-query.json";Q=R/"fresh-contact-geometry-query.json"
def compile(q=Q,g1=FG1):return compile_fresh_contact_geometry(g1,SEAL,G3,G2,G1,REQ,EX,EV,A,EQ,TQ,RQ,q)
def main()->int:
 r=compile();i=r["interbody_candidate"];e=r["environment_candidate"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate1_lineage_and_receipt_bound",r["gate_1_evidence_identity"]=="678733d4330ebed8e36f1a71e1eb9b72eea5d59e5bfe6cf222fb726a5ec557bd" and bool(r["fresh_multibody_state_receipt_id"]))
 ck("two_required_candidates_regenerated",r["candidate_count"]==2 and r["candidate_ids"]==["environment:sphere--moving-ceiling","interbody:sphere--chain-face"])
 ck("interbody_face_feature_persistent",i["feature"]=="face" and i["face_node_ids"]==["n1","n2","n3"] and min(i["barycentric_coordinates"])>0)
 ck("interbody_witness_reconstructs",i["witness_reconstruction_error_m"]<=1e-12)
 ck("interbody_normal_unit",i["unit_normal_error"]<=1e-12 and abs(sum(x*x for x in i["normal_face_to_sphere"])-1)<1e-12)
 ck("interbody_nominal_gap_positive",i["signed_gap_m"]>0)
 ck("interbody_all_eight_corners_separated",i["corner_count"]==8 and len(i["corner_records"])==8 and i["uncertain_signed_gap_interval_m"][0]>0 and i["uncertainty_classification"]=="robustly_separated")
 ck("interbody_relative_motion_separating",i["relative_normal_velocity_m_s"]>0)
 ck("environment_nominal_contact",abs(e["signed_gap_m"])<1e-12)
 ck("environment_sustained_normal_motion",abs(e["relative_normal_velocity_m_s"])<1e-12)
 ck("environment_interval_straddles_contact",e["corner_count"]==8 and e["uncertain_signed_gap_interval_m"][0]<0<e["uncertain_signed_gap_interval_m"][1] and e["uncertainty_classification"]=="contact_uncertain_within_measurement_interval")
 ck("fresh_geometry_changed_interbody_gap",r["fresh_geometry_differs_from_round650_terminal_interbody_gap"])
 ck("geometry_only_boundary",not r["event_times_computed"] and not r["contact_frames_relinearized"] and not r["collision_response_computed"])
 ck("nonexecuting_truth_boundary",not any(r[k] for k in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 ck("deterministic_receipt",compile()["fresh_contact_geometry_receipt_id"]==r["fresh_contact_geometry_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm651-g2-") as td:
  td=Path(td);out=td/"o.json";args=[sys.executable,str(ROOT/"build_fresh_contact_geometry.py"),"--fresh-gate1",str(FG1),"--seal",str(SEAL),"--gate3",str(G3),"--gate2",str(G2),"--action-gate1",str(G1),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--action",str(A),"--event-query",str(EQ),"--transition-query",str(TQ),"--reconciliation-query",str(RQ),"--geometry-query",str(Q),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(Q.read_text());att=[]
  for mut in (lambda x:x["sphere"].__setitem__("radius_m",.2),lambda x:x["interbody"].__setitem__("face_node_ids",["n0","n1","n2"]),lambda x:x["environment"].__setitem__("plane_offset_m",-.4),lambda x:x.__setitem__("uncertainty_policy","sampled"),lambda x:x.__setitem__("expected_interbody_classification","contact"),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (FreshContactGeometryError,ValueError,OSError):att.append(True)
  bad=json.loads(FG1.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(Q,bp);att.append(False)
  except (FreshContactGeometryError,ValueError,OSError):att.append(True)
  ck("cli_and_radius_feature_plane_uncertainty_classification_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["fresh_contact_geometry_receipt_id"]==r["fresh_contact_geometry_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);ev={"schema":"worldmodel.round651.fresh-multibody-contact-geometry-evidence.v1","round":651,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_contact_geometry_receipt_id":r["fresh_contact_geometry_receipt_id"],"gate_1_evidence_identity":r["gate_1_evidence_identity"],"candidate_count":2,"interbody_signed_gap_m":i["signed_gap_m"],"interbody_uncertain_signed_gap_interval_m":i["uncertain_signed_gap_interval_m"],"interbody_relative_normal_velocity_m_s":i["relative_normal_velocity_m_s"],"environment_signed_gap_m":e["signed_gap_m"],"environment_uncertain_signed_gap_interval_m":e["uncertain_signed_gap_interval_m"],"fresh_geometry_differs_from_round650_terminal_interbody_gap":True,"event_times_computed":False,"contact_frames_relinearized":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};ev["evidence_identity"]=hashlib.sha256(canonical(ev)).hexdigest();(ROOT/"data/round-651-fresh-multibody-contact-geometry-evidence.json").write_bytes(canonical(ev));assert passed==16,json.dumps(ev,indent=2);print(json.dumps(ev,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
