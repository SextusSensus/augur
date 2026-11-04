from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_event_driven_transition import MultibodyEventTransitionError,compile_multibody_event_transition
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 p={"gate6":ROOT/"data/round-649-multibody-monolithic-coulomb-response-evidence.json","gate5":ROOT/"data/round-649-multibody-coupled-delassus-evidence.json","gate4":ROOT/"data/round-649-multibody-contact-frame-jacobian-evidence.json","gate3":ROOT/"data/round-649-multibody-continuous-event-order-evidence.json","gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json","gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json","predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json","scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json","candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json","event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json","jacobian_query":ROOT/"examples/round649_multibody_contact_graph/contact-jacobian-query.json","delassus_query":ROOT/"examples/round649_multibody_contact_graph/coupled-delassus-query.json","response_query":ROOT/"examples/round649_multibody_contact_graph/monolithic-coulomb-response-query.json","transition_query":ROOT/"examples/round649_multibody_contact_graph/event-driven-transition-query.json"};names=tuple(p);q=json.loads(p["transition_query"].read_text(encoding="utf-8"))
 def compile_value(value=q,g6=p["gate6"]):
  with tempfile.TemporaryDirectory(prefix="wm649-g7-value-") as t:
   x=Path(t)/"query.json";x.write_bytes(canonical(value));return compile_multibody_event_transition(g6,*[p[n] for n in names[1:-1]],x)
 def rejected(value=q,g6=p["gate6"]):
  try:compile_value(value,g6)
  except (MultibodyEventTransitionError,OSError,ValueError):return True
  return False
 r=compile_multibody_event_transition(*[p[n] for n in names]);inter=r["terminal_interbody_contact"];env=r["terminal_environment_contact"]
 check("gate6_identity_and_receipt_bound",r["gate_6_evidence_identity"]=="7cf385ee45477369170b06d4588df0ba88b510b9cd694a283bdfd91bfe2f9f06" and r["multibody_coulomb_response_receipt_id"]=="f905185d85924e08966434a434dc9178e45c675b454da08f75b8ffd0814c4155")
 check("event_driven_transition_contract_verified",r["schema"]=="worldmodel.multibody-event-driven-transition.v1" and r["status"]=="impulse_once_implicit_multibody_transition_verified")
 check("exact_tie_event_and_remaining_horizon",r["event_time_s"]==.008 and abs(r["postevent_duration_s"]-.002)<1e-15)
 check("event_impulse_applied_exactly_once",r["event_impulse_application_count"]==1)
 check("implicit_substep_schedule_exact",r["postevent_substep_s"]==.001 and r["implicit_substep_count"]==2 and r["deformable_integrator"]=="backward_euler_linear_graph_elasticity")
 check("terminal_deformable_state_complete",len(r["terminal_deformable_position_m"])==7 and len(r["terminal_deformable_velocity_m_s"])==7)
 check("all_terminal_elements_positive",len(r["terminal_element_volume_m3"])==4 and r["minimum_terminal_element_volume_m3"]>=.02)
 check("rigid_translation_and_rotation_advanced",len(r["terminal_rigid_center_m"])==3 and len(r["terminal_rigid_angular_velocity_rad_s"])==3 and r["terminal_rigid_orientation_quaternion_wxyz"]!=[1.,0.,0.,0.])
 check("rigid_orientation_unit_norm",r["orientation_norm_error"]<=1e-12)
 check("environment_contact_persists",abs(env["signed_gap_m"])<=1e-10)
 check("interbody_contact_releases_without_feature_loss",inter["signed_gap_m"]>0 and inter["feature"]=="face" and min(inter["barycentric_coordinates"])>0)
 check("postevent_linear_momentum_preserved",r["linear_momentum_drift_kg_m_s"]<=1e-9)
 check("implicit_deformable_energy_nonincreasing",r["maximum_postevent_energy_increase_j"]<=1e-8 and r["terminal_deformable_energy_j"]<=r["postevent_deformable_energy_j"]+1e-8)
 check("analytical_nonexecuting_boundary",r["simulation_step_computed"] and not any(r[n] for n in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_event_transition(*[p[n] for n in names])["multibody_transition_receipt_id"]==r["multibody_transition_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g7-") as t:
  root=Path(t);out=root/"deep/output.json";cmd=[sys.executable,str(ROOT/"build_multibody_event_driven_transition.py")]
  for n,x in p.items():cmd.extend(["--"+n.replace("_","-"),str(x)])
  cmd.extend(["--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
  relocated=run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["multibody_transition_receipt_id"]==r["multibody_transition_receipt_id"]
  schedule=copy.deepcopy(q);schedule["postevent_substep_s"]=.0007;gap=copy.deepcopy(q);gap["minimum_terminal_interbody_gap_m"]=.001;integrator=copy.deepcopy(q);integrator["deformable_integrator"]="explicit_euler";authority=copy.deepcopy(q);authority["authority"]["physical_execution_authorized"]=True;g=json.loads(p["gate6"].read_text(encoding="utf-8"));g["evidence_identity"]="0"*64;bad=root/"gate6.json";bad.write_bytes(canonical(g));check("cli_and_schedule_gap_integrator_authority_lineage_controls",relocated and rejected(schedule) and rejected(gap) and rejected(integrator) and rejected(authority) and rejected(g6=bad))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.multibody-event-driven-transition-evidence.v1","round":649,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_transition_receipt_id":r["multibody_transition_receipt_id"],"gate_6_evidence_identity":r["gate_6_evidence_identity"],"event_impulse_application_count":r["event_impulse_application_count"],"implicit_substep_count":r["implicit_substep_count"],"minimum_terminal_element_volume_m3":r["minimum_terminal_element_volume_m3"],"terminal_interbody_gap_m":inter["signed_gap_m"],"terminal_environment_gap_m":env["signed_gap_m"],"orientation_norm_error":r["orientation_norm_error"],"linear_momentum_drift_kg_m_s":r["linear_momentum_drift_kg_m_s"],"maximum_postevent_energy_increase_j":r["maximum_postevent_energy_increase_j"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-multibody-event-driven-transition-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
