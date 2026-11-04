from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_multibody_contact_jacobian import FreshContactJacobianError,compile_fresh_contact_jacobian
from src.nonlocal_tetrahedral_chain_contract import canonical
FG2=ROOT/"data/round-651-fresh-multibody-contact-geometry-evidence.json";FG1=ROOT/"data/round-651-fresh-multibody-state-reconciliation-evidence.json";SEAL=ROOT/"data/round-650-packaging-regression-seal-evidence.json";G3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";G2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";G1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";D=ROOT/"examples/round650_embodied_action_planning";A=D/"actuator-action.json";EQ=D/"action-conditioned-event-query.json";TQ=D/"action-conditioned-coupled-transition-query.json";R=ROOT/"examples/round651_fresh_state_revalidation";RQ=R/"fresh-observation-reconciliation-query.json";GQ=R/"fresh-contact-geometry-query.json";Q=R/"fresh-contact-jacobian-query.json"
def compile(q=Q,g2=FG2):return compile_fresh_contact_jacobian(g2,FG1,SEAL,G3,G2,G1,REQ,EX,EV,A,EQ,TQ,RQ,GQ,q)
def main()->int:
 r=compile();frames=r["contact_frames"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate2_lineage_and_receipt_bound",r["gate_2_evidence_identity"]=="2c1d1af2fe2daa8c290fbd2c413619453038e030efa3507c565d72f19f06631a" and bool(r["fresh_contact_geometry_receipt_id"]))
 ck("fresh_sequence_41_bound",r["state_sequence"]==41 and bool(r["fresh_multibody_state_receipt_id"]))
 ck("two_contact_frames_relinearized",[x["contact_id"] for x in frames]==["environment:sphere--moving-ceiling","interbody:sphere--chain-face"])
 ck("frames_right_handed_orthonormal",r["maximum_frame_error"]<=1e-12 and all(abs(x["frame_determinant"]-1)<=1e-12 for x in frames))
 ck("rigid_contact_offsets_radius_consistent",all(abs(sum(v*v for v in x["rigid_contact_offset_m"])**.5-.1)<=1e-12 for x in frames))
 ck("generalized_velocity_layout_complete",r["generalized_velocity_dimension"]==27 and r["stacked_jacobian_shape"]==[6,27])
 ck("stacked_operator_full_row_rank",r["stacked_jacobian_rank"]==6 and r["stacked_jacobian_nonzero_count"]==51)
 ck("barycentric_deformable_scattering_present",all(any(abs(r["stacked_jacobian"][row][col])>0 for col in range(3,12)) for row in range(3,6)))
 ck("moving_environment_affine_bias_explicit",r["affine_environment_velocity_bias_m_s"]==[-40.,0.,0.,0.,0.,0.])
 ck("matrix_direct_velocity_closure",r["maximum_kinematic_error_m_s"]<=1e-12)
 ck("fresh_geometry_normal_velocity_closure",r["maximum_normal_velocity_error_m_s"]<=1e-12)
 ck("virtual_power_duality",r["power_duality_error_w"]<=1e-12)
 ck("rotation_covariance",max(r["rotation_error"],r["rotation_component_covariance_error_m_s"],r["rotation_generalized_impulse_covariance_error"])<=1e-12)
 ck("kinematics_only_boundary",not r["mass_or_compliance_assembled"] and not r["contact_response_solved"] and not r["simulation_step_computed"])
 ck("nonexecuting_truth_boundary",not any(r[k] for k in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm651-g3-") as td:
  td=Path(td);out=td/"o.json";args=[sys.executable,str(ROOT/"build_fresh_contact_jacobian.py"),"--fresh-gate2",str(FG2),"--fresh-gate1",str(FG1),"--seal",str(SEAL),"--gate3",str(G3),"--gate2",str(G2),"--action-gate1",str(G1),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--action",str(A),"--event-query",str(EQ),"--transition-query",str(TQ),"--reconciliation-query",str(RQ),"--geometry-query",str(GQ),"--jacobian-query",str(Q),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(Q.read_text());att=[]
  for mut in (lambda x:x.__setitem__("frame_policy","arbitrary"),lambda x:x.__setitem__("generalized_velocity_order",[]),lambda x:x.__setitem__("contact_order",list(reversed(x["contact_order"]))),lambda x:x.__setitem__("expected_stacked_rank",5),lambda x:x.__setitem__("maximum_kinematic_error_m_s",1e-20),lambda x:x["covariance_rotation"].__setitem__(0,[1.,0.,0.]),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (FreshContactJacobianError,ValueError,OSError):att.append(True)
  bad=json.loads(FG2.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(Q,bp);att.append(False)
  except (FreshContactJacobianError,ValueError,OSError):att.append(True)
  ck("determinism_cli_and_frame_layout_rank_tolerance_covariance_authority_lineage_controls",compile()["fresh_contact_jacobian_receipt_id"]==r["fresh_contact_jacobian_receipt_id"] and run.returncode==0 and json.loads(out.read_text())["fresh_contact_jacobian_receipt_id"]==r["fresh_contact_jacobian_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);ev={"schema":"worldmodel.round651.fresh-multibody-contact-frame-jacobian-evidence.v1","round":651,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_contact_jacobian_receipt_id":r["fresh_contact_jacobian_receipt_id"],"gate_2_evidence_identity":r["gate_2_evidence_identity"],"state_sequence":41,"stacked_jacobian_shape":[6,27],"stacked_jacobian_rank":r["stacked_jacobian_rank"],"stacked_jacobian_nonzero_count":r["stacked_jacobian_nonzero_count"],"maximum_frame_error":r["maximum_frame_error"],"maximum_kinematic_error_m_s":r["maximum_kinematic_error_m_s"],"maximum_normal_velocity_error_m_s":r["maximum_normal_velocity_error_m_s"],"power_duality_error_w":r["power_duality_error_w"],"rotation_component_covariance_error_m_s":r["rotation_component_covariance_error_m_s"],"mass_or_compliance_assembled":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};ev["evidence_identity"]=hashlib.sha256(canonical(ev)).hexdigest();(ROOT/"data/round-651-fresh-multibody-contact-frame-jacobian-evidence.json").write_bytes(canonical(ev));assert passed==16,json.dumps(ev,indent=2);print(json.dumps(ev,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
