from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_contact_frame_jacobian import MultibodyContactJacobianError,compile_multibody_contact_jacobian
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 p={"gate3":ROOT/"data/round-649-multibody-continuous-event-order-evidence.json","gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json","gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json","predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json","scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json","candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json","event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json","jacobian_query":ROOT/"examples/round649_multibody_contact_graph/contact-jacobian-query.json"};query=json.loads(p["jacobian_query"].read_text(encoding="utf-8"))
 def compile_value(q=query,g3=p["gate3"]):
  with tempfile.TemporaryDirectory(prefix="wm649-g4-value-") as t:
   x=Path(t)/"query.json";x.write_bytes(canonical(q));return compile_multibody_contact_jacobian(g3,p["gate2"],p["gate1"],p["predecessor"],p["mesh"],p["scene"],p["candidate_query"],p["event_query"],x)
 def rejected(q=query,g3=p["gate3"]):
  try:compile_value(q,g3)
  except (MultibodyContactJacobianError,OSError,ValueError):return True
  return False
 r=compile_multibody_contact_jacobian(*[p[n] for n in ("gate3","gate2","gate1","predecessor","mesh","scene","candidate_query","event_query","jacobian_query")]);J=r["stacked_jacobian"];frames=r["contact_frames"]
 check("gate3_identity_and_receipt_bound",r["gate_3_evidence_identity"]=="9744ccbb55a13d5704a5471fc6891f674a2ec02b8615b4353259c5c8dcfd3a9f" and r["continuous_event_order_receipt_id"]=="4a310f043bbb1d22c56a7f964546c5b696087683091e62ba24d0255fa03ac615")
 check("stacked_multibody_kinematics_verified",r["schema"]=="worldmodel.multibody-contact-frame-jacobian.v1" and r["status"]=="stacked_multibody_contact_kinematics_verified")
 check("exact_tie_evaluation_time",abs(r["evaluation_time_s"]-.008)<1e-15)
 check("generalized_state_and_operator_dimensions",r["generalized_velocity_dimension"]==27 and r["stacked_jacobian_shape"]==[6,27] and len(J)==6 and all(len(row)==27 for row in J))
 check("full_contact_row_rank",r["stacked_jacobian_rank"]==6)
 check("right_handed_contact_frames",len(frames)==2 and all(abs(x["frame_determinant"]-1)<1e-12 for x in frames))
 check("rigid_angular_surface_terms_present",sum(abs(J[i][j])>1e-15 for i in range(6) for j in range(24,27))>=4)
 check("deformable_face_two_sided_terms_present",sum(abs(J[i][j])>1e-15 for i in range(3,6) for j in range(21))>=9)
 check("moving_environment_bias_present",any(abs(x)>1e-12 for x in r["affine_environment_velocity_bias_m_s"][:3]) and all(abs(x)<1e-15 for x in r["affine_environment_velocity_bias_m_s"][3:]))
 check("direct_and_matrix_kinematics_agree",r["maximum_kinematic_error_m_s"]<=1e-12 and len(r["matrix_contact_velocity_m_s"])==6)
 check("affine_virtual_power_duality",r["power_duality_error_w"]<=1e-12 and abs(r["relative_contact_power_w"]-(r["body_power_w"]+r["environment_bias_power_w"]))<=1e-12)
 check("proper_rotation_covariance",max(r["rotation_orthogonality_error"],r["rotation_determinant_error"],r["rotation_component_covariance_error_m_s"],r["rotation_generalized_impulse_covariance_error"])<=1e-12)
 check("kinematic_only_nonexecuting_boundary",not any(r[n] for n in ("contact_response_solved","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_contact_jacobian(*[p[n] for n in ("gate3","gate2","gate1","predecessor","mesh","scene","candidate_query","event_query","jacobian_query")])["multibody_contact_jacobian_receipt_id"]==r["multibody_contact_jacobian_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g4-") as t:
  root=Path(t);out=root/"deep/output.json";cmd=[sys.executable,str(ROOT/"build_multibody_contact_jacobian.py")]
  for n,x in p.items():cmd.extend(["--"+n.replace("_","-"),str(x)])
  cmd.extend(["--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
  check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["multibody_contact_jacobian_receipt_id"]==r["multibody_contact_jacobian_receipt_id"])
  order=copy.deepcopy(query);order["contact_order"].reverse();rotation=copy.deepcopy(query);rotation["covariance_rotation"][0][0]=.4;authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True
  g=json.loads(p["gate3"].read_text(encoding="utf-8"));g["evidence_identity"]="0"*64;bad=root/"gate3.json";bad.write_bytes(canonical(g))
  check("order_rotation_authority_and_lineage_attacks_rejected",rejected(order) and rejected(rotation) and rejected(authority) and rejected(g3=bad))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.multibody-contact-frame-jacobian-evidence.v1","round":649,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_contact_jacobian_receipt_id":r["multibody_contact_jacobian_receipt_id"],"gate_3_evidence_identity":r["gate_3_evidence_identity"],"stacked_jacobian_shape":r["stacked_jacobian_shape"],"stacked_jacobian_rank":r["stacked_jacobian_rank"],"stacked_jacobian_nonzero_count":r["stacked_jacobian_nonzero_count"],"power_duality_error_w":r["power_duality_error_w"],"rotation_component_covariance_error_m_s":r["rotation_component_covariance_error_m_s"],"repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-multibody-contact-frame-jacobian-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
