from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.action_conditioned_multibody_event_timing import ActionConditionedEventError,compile_action_conditioned_events
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 g1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";pred=ROOT/"data/round-649-packaging-regression-seal-evidence.json";mesh=ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json";scene=ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json";action=ROOT/"examples/round650_embodied_action_planning/actuator-action.json";qp=ROOT/"examples/round650_embodied_action_planning/action-conditioned-event-query.json";query=json.loads(qp.read_text());r=compile_action_conditioned_events(g1,pred,mesh,scene,action,qp);b=r["branches"]
 def compile_value(v=query,g1p=g1,sp=scene,ap=action):
  with tempfile.TemporaryDirectory(prefix="wm650-g2-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v));return compile_action_conditioned_events(g1p,pred,mesh,sp,ap,p)
 def rejected(v=query,g1p=g1,sp=scene,ap=action):
  try:compile_value(v,g1p,sp,ap)
  except (ActionConditionedEventError,OSError,ValueError):return True
  return False
 check("gate1_lineage_and_receipt_bound",r["gate_1_evidence_identity"]=="62a70837ec80ca03d1860997c8d1a51d94ab8df33333c3f082560744b251a813" and r["multibody_action_receipt_id"]=="610697b2440b1c0599a307f547550ec605b42840c2b71129784f859547fd60d0")
 check("three_matched_action_branches",r["branch_count"]==3 and [x["branch_id"] for x in b]==["reverse","hold","forward"] and [x["command_scale"] for x in b]==[-1.0,0.0,1.0])
 check("action_conditioned_accelerations",b[0]["rigid_linear_acceleration_m_s2"]==[-5.0,2.5,-1.5] and b[1]["rigid_linear_acceleration_m_s2"]==[0.0,-0.0,0.0] and b[2]["rigid_linear_acceleration_m_s2"]==[5.0,-2.5,1.5])
 check("all_declared_candidates_retained",r["all_candidates_retained"] and all(len(x["candidate_contact_ids"])==2 for x in b))
 check("all_gap_endpoints_cross",all(x["environment_start_gap_m"]>0>x["environment_end_gap_m"] and x["interbody_start_gap_m"]>0>x["interbody_end_gap_m"] for x in b))
 check("root_brackets_certified",all(0<x["environment_root_bracket_s"][1]-x["environment_root_bracket_s"][0]<=2.1e-11 and 0<x["interbody_root_bracket_s"][1]-x["interbody_root_bracket_s"][0]<=2.1e-11 for x in b))
 check("environment_first_in_all_branches",r["all_branches_environment_first"] and all(x["event_order"]==["environment:sphere--moving-ceiling","interbody:sphere--chain-face"] for x in b))
 check("strict_separation_preserved",min(x["strict_event_separation_s"] for x in b)>0.002)
 check("hold_recovers_round649_timing",abs(b[1]["environment_event_time_s"]-0.005611367473635229)<1e-15 and abs(b[1]["interbody_event_time_s"]-0.008)<1e-15)
 check("environment_timing_monotone",b[0]["environment_event_time_s"]>b[1]["environment_event_time_s"]>b[2]["environment_event_time_s"])
 check("interbody_timing_monotone",b[0]["interbody_event_time_s"]<b[1]["interbody_event_time_s"]<b[2]["interbody_event_time_s"])
 check("nontrivial_action_effect",r["environment_event_time_span_s"]>1e-6 and r["interbody_event_time_span_s"]>5e-6)
 check("nonexecuting_truth_boundary",not any(r[k] for k in ("contact_response_computed","state_transition_computed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_action_conditioned_events(g1,pred,mesh,scene,action,qp)["action_conditioned_event_receipt_id"]==r["action_conditioned_event_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g2-cli-") as td:
  out=Path(td)/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_action_conditioned_multibody_events.py"),"--gate1",str(g1),"--predecessor",str(pred),"--mesh",str(mesh),"--scene",str(scene),"--action",str(action),"--query",str(qp),"--output",str(out)],cwd=td,capture_output=True,text=True);check("relocated_cli_verified",run.returncode==0 and json.loads(out.read_text())["action_conditioned_event_receipt_id"]==r["action_conditioned_event_receipt_id"])
  scale=copy.deepcopy(query);scale["action_branches"][2]["command_scale"]=2.0;order=copy.deepcopy(query);order["action_branches"].reverse();tol=copy.deepcopy(query);tol["root_time_tolerance_s"]=1e-3;auth=copy.deepcopy(query);auth["authority"]["physical_execution_authorized"]=True;gv=json.loads(g1.read_text());gv["evidence_identity"]="0"*64;badg=Path(td)/"g1.json";badg.write_bytes(canonical(gv));av=json.loads(action.read_text());av["actuators"][0]["command"]["force_n"][0]=100.0;bada=Path(td)/"a.json";bada.write_bytes(canonical(av));check("scale_order_tolerance_authority_action_lineage_attacks_rejected",all((rejected(scale),rejected(order),rejected(tol),rejected(auth),rejected(g1p=badg),rejected(ap=bada))))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.action-conditioned-multibody-event-timing-evidence.v1","round":650,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"action_conditioned_event_receipt_id":r["action_conditioned_event_receipt_id"],"gate_1_evidence_identity":r["gate_1_evidence_identity"],"branch_count":3,"environment_event_time_span_s":r["environment_event_time_span_s"],"interbody_event_time_span_s":r["interbody_event_time_span_s"],"minimum_strict_event_separation_s":min(x["strict_event_separation_s"] for x in b),"repository_fixture_only":True,"contact_response_computed":False,"state_transition_computed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);return 0
if __name__=="__main__":raise SystemExit(main())
