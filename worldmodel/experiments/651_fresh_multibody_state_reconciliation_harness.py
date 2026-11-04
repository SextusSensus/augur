from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_multibody_state_reconciliation import FreshMultibodyStateError,compile_fresh_multibody_state
from src.nonlocal_tetrahedral_chain_contract import canonical
SEAL=ROOT/"data/round-650-packaging-regression-seal-evidence.json";G3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";G2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";G1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";D=ROOT/"examples/round650_embodied_action_planning";A=D/"actuator-action.json";EQ=D/"action-conditioned-event-query.json";TQ=D/"action-conditioned-coupled-transition-query.json";Q=ROOT/"examples/round651_fresh_state_revalidation/fresh-observation-reconciliation-query.json"
def compile(q=Q,seal=SEAL):return compile_fresh_multibody_state(seal,G3,G2,G1,REQ,EX,EV,A,EQ,TQ,q)
def main()->int:
 r=compile();s=r["complete_state"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("round650_seal_and_transition_lineage_bound",r["round_650_seal_evidence_identity"]=="2477af9e31623db9db4056b87c02c1d68164ffafadf8788d2c28ba077c2161a4" and bool(r["base_transition_receipt_id"]))
 ck("strictly_newer_state_sequence",s["state_sequence"]==41)
 ck("fresh_observation_age_bounded",0<=r["observation_age_s"]<=.02)
 ck("complete_seven_node_positions",set(s["deformable_position_m"])=={f"n{i}" for i in range(7)} and all(len(v)==3 for v in s["deformable_position_m"].values()))
 ck("complete_seven_node_velocities",set(s["deformable_velocity_m_s"])=={f"n{i}" for i in range(7)} and all(len(v)==3 for v in s["deformable_velocity_m_s"].values()))
 ck("complete_rigid_state",len(s["rigid_center_m"])==len(s["rigid_linear_velocity_m_s"])==len(s["rigid_angular_velocity_rad_s"])==3 and len(s["rigid_orientation_quaternion_wxyz"])==4)
 ck("observed_rigid_channels_applied",s["rigid_center_m"]==[.461,.460,.250] and s["rigid_linear_velocity_m_s"]==[20.,20.,-40.])
 ck("explicit_channel_provenance",r["observed_channel_count"]==2 and r["carried_channel_count"]==4 and set(r["channel_provenance"].values())=={"fresh_observation","carried_from_verified_forward_transition"})
 ck("nonzero_prediction_measurement_residual",r["rigid_center_measurement_residual_norm_m"]>.0006)
 ck("dimensioned_uncertainty_intervals",len(r["rigid_center_interval_m"])==len(r["rigid_linear_velocity_interval_m_s"])==3 and all(a<b for a,b in r["rigid_center_interval_m"]+r["rigid_linear_velocity_interval_m_s"]))
 ck("positive_element_volumes",len(r["element_volumes_m3"])==4 and r["minimum_element_volume_m3"]>=.16)
 ck("unit_orientation",r["orientation_norm_error"]<=1e-12)
 ck("complete_state_without_geometry_claim",r["complete_state_materialized"] and not r["fresh_contact_geometry_computed"])
 ck("nonvisual_nonexecuting_truth_boundary",not any(r[k] for k in ("visual_processing_performed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 ck("deterministic_receipt",compile()["fresh_multibody_state_receipt_id"]==r["fresh_multibody_state_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm651-g1-") as td:
  td=Path(td);out=td/"deep/o.json";args=[sys.executable,str(ROOT/"build_fresh_multibody_state.py"),"--seal",str(SEAL),"--gate3",str(G3),"--gate2",str(G2),"--gate1",str(G1),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--action",str(A),"--event-query",str(EQ),"--transition-query",str(TQ),"--reconciliation-query",str(Q),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(Q.read_text());att=[]
  for mut in (lambda x:x["fresh_observation"].__setitem__("state_sequence",40),lambda x:x["fresh_observation"].__setitem__("evaluation_timestamp_s",12.6),lambda x:x["fresh_observation"].__setitem__("valid",False),lambda x:x["fresh_observation"].__setitem__("center_half_width_m",[-1,0,0]),lambda x:x.__setitem__("carried_channels",[]),lambda x:x["modalities"].__setitem__("image_input",True),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (FreshMultibodyStateError,ValueError,OSError):att.append(True)
  bad=json.loads(SEAL.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(Q,bp);att.append(False)
  except (FreshMultibodyStateError,ValueError,OSError):att.append(True)
  ck("cli_and_sequence_freshness_validity_uncertainty_modality_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["fresh_multibody_state_receipt_id"]==r["fresh_multibody_state_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round651.fresh-multibody-state-reconciliation-evidence.v1","round":651,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_multibody_state_receipt_id":r["fresh_multibody_state_receipt_id"],"round_650_seal_evidence_identity":r["round_650_seal_evidence_identity"],"state_sequence":41,"observed_channel_count":2,"carried_channel_count":4,"rigid_center_measurement_residual_norm_m":r["rigid_center_measurement_residual_norm_m"],"minimum_element_volume_m3":r["minimum_element_volume_m3"],"complete_state_materialized":True,"fresh_contact_geometry_computed":False,"repository_fixture_only":True,"visual_processing_performed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-651-fresh-multibody-state-reconciliation-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
