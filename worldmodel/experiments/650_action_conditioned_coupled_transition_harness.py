from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.action_conditioned_coupled_transition import ActionConditionedTransitionError,compile_action_conditioned_coupled_transition
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 g2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";g1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";request=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";examples=ROOT/"examples";evidence=ROOT/"data";action=ROOT/"examples/round650_embodied_action_planning/actuator-action.json";eq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-event-query.json";tq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-coupled-transition-query.json";query=json.loads(tq.read_text());r=compile_action_conditioned_coupled_transition(g2,g1,request,examples,evidence,action,eq,tq);b=r["branches"]
 def compile_value(v=query,g2p=g2,ap=action,eqp=eq):
  with tempfile.TemporaryDirectory(prefix="wm650-g3-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v));return compile_action_conditioned_coupled_transition(g2p,g1,request,examples,evidence,ap,eqp,p)
 def rejected(v=query,g2p=g2,ap=action,eqp=eq):
  try:compile_value(v,g2p,ap,eqp)
  except (ActionConditionedTransitionError,OSError,ValueError):return True
  return False
 check("gate2_lineage_and_receipt_bound",r["gate_2_evidence_identity"]=="2ee1016bbd6fe555177746b0465ec6f36a8d06fbd9fd85a88e70816e7bc83799" and r["action_conditioned_event_receipt_id"]=="f3e3a420029e36f05356036d29092d00d8528c6c3398e8da7004f7dd58ab6965")
 check("three_complete_next_state_branches",r["branch_count"]==3 and r["complete_next_states_returned"] and all(x["terminal_state"]["time_s"]==.01 for x in b))
 check("environment_event_uses_gate2_prediction",all(abs(x["predicted_free_environment_event_time_s"]-y)<1e-15 for x,y in zip(b,[.005612291479587373,.00561136747363523,.00561044407586432])))
 check("interbody_event_redetected_after_response",r["event_redetection_performed"] and all(x["redetected_interbody_event_time_s"]<.0074 for x in b))
 check("free_flight_schedule_materially_revised",all(x["event_time_revision_s"]<-.0006 for x in b))
 check("regime_change_preserved",all(x["environment_impact"]["regime"]==["sticking"] and x["coupled_arrival_response"]["regimes"]==["sliding","sticking"] for x in b))
 check("coupled_cross_contact_response",min(x["coupled_arrival_response"]["cross_contact_block_frobenius"] for x in b)>1.17)
 check("normal_cone_alignment_certificates",all(max(x["environment_impact"]["normal_complementarity_residual_n_m"],x["coupled_arrival_response"]["normal_complementarity_residual_n_m"])<1e-8 and max(x["environment_impact"]["coulomb_residual_n_s"],x["coupled_arrival_response"]["coulomb_residual_n_s"])<1e-8 and max(x["environment_impact"]["alignment_residual"],x["coupled_arrival_response"]["alignment_residual"])<1e-5 for x in b))
 check("friction_is_nondriving",all(x["environment_impact"]["friction_work_j"]<=1e-10 and x["coupled_arrival_response"]["friction_work_j"]<=1e-10 for x in b))
 check("terminal_contact_nonpenetration",all(x["terminal_state"]["terminal_environment_gap_m"]>=-1e-10 and x["terminal_state"]["terminal_interbody_gap_m"]>=-1e-10 for x in b))
 check("bounded_disclosed_preprojection_drift",max(x["maximum_preprojection_interbody_drift_m"] for x in b)<.0003 and max(x["maximum_preprojection_environment_penetration_m"] for x in b)<2e-6)
 check("positive_elements_and_unit_orientations",all(x["terminal_state"]["minimum_element_volume_m3"]>.16 and x["terminal_state"]["orientation_norm_error"]<1e-12 for x in b))
 centers=[np.array(x["terminal_state"]["rigid_center_m"]) for x in b];check("action_branches_produce_distinct_states",r["distinct_terminal_state_count"]==3 and min(np.linalg.norm(centers[i]-centers[j]) for i in range(3) for j in range(i))>1e-8)
 check("nonexecuting_truth_boundary",not r["sequential_contact_overwrite_used"] and not any(r[k] for k in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_action_conditioned_coupled_transition(g2,g1,request,examples,evidence,action,eq,tq)["action_conditioned_transition_receipt_id"]==r["action_conditioned_transition_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g3-cli-") as td:
  out=Path(td)/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_action_conditioned_coupled_transition.py"),"--gate2",str(g2),"--gate1",str(g1),"--request",str(request),"--examples-root",str(examples),"--evidence-root",str(evidence),"--action",str(action),"--event-query",str(eq),"--transition-query",str(tq),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=120);schedule=copy.deepcopy(query);schedule["event_schedule"]="simultaneous";solver=copy.deepcopy(query);solver["contact_solver"]="sequential";drift=copy.deepcopy(query);drift["maximum_preprojection_interbody_drift_m"]=1e-6;auth=copy.deepcopy(query);auth["authority"]["physical_execution_authorized"]=True;gv=json.loads(g2.read_text());gv["evidence_identity"]="0"*64;badg=Path(td)/"g2.json";badg.write_bytes(canonical(gv));av=json.loads(action.read_text());av["actuators"][0]["command"]["force_n"][0]=100.;bada=Path(td)/"a.json";bada.write_bytes(canonical(av));check("cli_and_schedule_solver_drift_authority_action_lineage_controls",run.returncode==0 and json.loads(out.read_text())["action_conditioned_transition_receipt_id"]==r["action_conditioned_transition_receipt_id"] and all((rejected(schedule),rejected(solver),rejected(drift),rejected(auth),rejected(g2p=badg),rejected(ap=bada))))
 passed=sum(x["passed"] for x in checks);revisions=[x["event_time_revision_s"] for x in b];e={"schema":"worldmodel.round650.action-conditioned-coupled-transition-evidence.v1","round":650,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"action_conditioned_transition_receipt_id":r["action_conditioned_transition_receipt_id"],"gate_2_evidence_identity":r["gate_2_evidence_identity"],"branch_count":3,"minimum_event_time_revision_s":min(revisions),"maximum_event_time_revision_s":max(revisions),"minimum_cross_contact_block_frobenius":min(x["coupled_arrival_response"]["cross_contact_block_frobenius"] for x in b),"maximum_preprojection_interbody_drift_m":max(x["maximum_preprojection_interbody_drift_m"] for x in b),"minimum_terminal_element_volume_m3":min(x["terminal_state"]["minimum_element_volume_m3"] for x in b),"complete_next_states_returned":True,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);return 0
if __name__=="__main__":raise SystemExit(main())
