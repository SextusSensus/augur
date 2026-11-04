from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.physical_goal_cost_constraint_evaluation import PhysicalGoalEvaluationError,compile_physical_goal_evaluation
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 g4=ROOT/"data/round-650-matched-action-causal-effect-attribution-evidence.json";g3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";g2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";g1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";request=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";examples=ROOT/"examples";evidence=ROOT/"data";action=ROOT/"examples/round650_embodied_action_planning/actuator-action.json";eq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-event-query.json";tq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-coupled-transition-query.json";aq=ROOT/"examples/round650_embodied_action_planning/causal-effect-attribution-query.json";vq=ROOT/"examples/round650_embodied_action_planning/physical-goal-cost-constraint-query.json";query=json.loads(vq.read_text());r=compile_physical_goal_evaluation(g4,g3,g2,g1,request,examples,evidence,action,eq,tq,aq,vq);e=r["branch_evaluations"];by={x["branch_id"]:x for x in e}
 def compile_value(v=query,g4p=g4,tqp=tq):
  with tempfile.TemporaryDirectory(prefix="wm650-g5-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v));return compile_physical_goal_evaluation(g4p,g3,g2,g1,request,examples,evidence,action,eq,tqp,aq,p)
 def rejected(v=query,g4p=g4,tqp=tq):
  try:compile_value(v,g4p,tqp)
  except (PhysicalGoalEvaluationError,OSError,ValueError):return True
  return False
 check("gate4_lineage_and_receipt_bound",r["gate_4_evidence_identity"]=="da03441d612cf3ae626965d9a9ecfd29a51db3733e430a14e5dcb78ea043e72b" and r["matched_action_causal_effect_receipt_id"]=="a9afb43bec5bbbfdf0f7d838b99802f381b3461b28087327b0bb6f32d11b60b2")
 check("dimensioned_goal_contract",r["goal"]["target_rigid_center_m"]==[.461,.460,.250] and r["goal"]["position_scale_m"]==.001)
 check("seven_explicit_cost_terms",r["cost_term_count"]==7 and all(len(x["normalized_weighted_cost_terms"])==7 for x in e))
 check("eight_explicit_hard_constraints",r["hard_constraint_count"]==8 and all(len(x["constraint_margins"])==8 for x in e))
 check("all_declared_branches_feasible",r["feasible_branch_ids"]==["reverse","hold","forward"] and all(x["feasible"] for x in e))
 check("all_costs_finite_nonnegative",all(math.isfinite(x["total_cost"]) and x["total_cost"]>=0 and all(math.isfinite(v) and v>=0 for v in x["normalized_weighted_cost_terms"].values()) for x in e))
 check("advisory_ranking_forward_hold_reverse",r["advisory_cost_ranking"]==["forward","hold","reverse"] and by["forward"]["total_cost"]<by["hold"]["total_cost"]<by["reverse"]["total_cost"])
 check("position_error_improves_monotonically",by["forward"]["dimensioned_metrics"]["position_error_m"]<by["hold"]["dimensioned_metrics"]["position_error_m"]<by["reverse"]["dimensioned_metrics"]["position_error_m"])
 check("velocity_error_improves_monotonically",by["forward"]["dimensioned_metrics"]["velocity_error_m_s"]<by["hold"]["dimensioned_metrics"]["velocity_error_m_s"]<by["reverse"]["dimensioned_metrics"]["velocity_error_m_s"])
 check("control_effort_symmetric_and_hold_zero",by["reverse"]["dimensioned_metrics"]["control_effort_scale"]==by["forward"]["dimensioned_metrics"]["control_effort_scale"]==1 and by["hold"]["dimensioned_metrics"]["control_effort_scale"]==0)
 check("contact_impulse_and_drift_bounded",all(x["dimensioned_metrics"]["total_contact_impulse_n_s"]<410 and x["dimensioned_metrics"]["stabilization_drift_m"]<.0003 for x in e))
 check("volume_gap_orientation_constraints_hold",all(x["constraint_margins"][k]>=-1e-15 for x in e for k in ("element_volume_m3","environment_gap_m","interbody_gap_m","orientation_norm_error")))
 check("ranking_advisory_no_action_selected",r["ranking_is_advisory_only"] and not r["action_selected"])
 check("nonexecuting_truth_boundary",not any(r[k] for k in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_physical_goal_evaluation(g4,g3,g2,g1,request,examples,evidence,action,eq,tq,aq,vq)["physical_goal_evaluation_receipt_id"]==r["physical_goal_evaluation_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g5-cli-") as td:
  out=Path(td)/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_physical_goal_evaluation.py"),"--gate4",str(g4),"--gate3",str(g3),"--gate2",str(g2),"--gate1",str(g1),"--request",str(request),"--examples-root",str(examples),"--evidence-root",str(evidence),"--action",str(action),"--event-query",str(eq),"--transition-query",str(tq),"--attribution-query",str(aq),"--evaluation-query",str(vq),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=120);goal=copy.deepcopy(query);goal["goal"]["position_scale_m"]=1.;weights=copy.deepcopy(query);weights["cost_weights"]["position"]=-1.;constraint=copy.deepcopy(query);constraint["hard_constraints"]["maximum_total_contact_impulse_n_s"]=1.;rank=copy.deepcopy(query);rank["ranking_is_advisory_only"]=False;auth=copy.deepcopy(query);auth["authority"]["physical_execution_authorized"]=True;gv=json.loads(g4.read_text());gv["evidence_identity"]="0"*64;badg=Path(td)/"g4.json";badg.write_bytes(canonical(gv));check("cli_and_goal_weight_constraint_ranking_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["physical_goal_evaluation_receipt_id"]==r["physical_goal_evaluation_receipt_id"] and all((rejected(goal),rejected(weights),rejected(constraint),rejected(rank),rejected(auth),rejected(g4p=badg))))
 passed=sum(x["passed"] for x in checks);costs={x["branch_id"]:x["total_cost"] for x in e};evidence_out={"schema":"worldmodel.round650.physical-goal-cost-constraint-evaluation-evidence.v1","round":650,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"physical_goal_evaluation_receipt_id":r["physical_goal_evaluation_receipt_id"],"gate_4_evidence_identity":r["gate_4_evidence_identity"],"feasible_branch_count":len(r["feasible_branch_ids"]),"cost_term_count":7,"hard_constraint_count":8,"branch_total_costs":costs,"advisory_cost_ranking":r["advisory_cost_ranking"],"action_selected":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence_out["evidence_identity"]=hashlib.sha256(canonical(evidence_out)).hexdigest();(ROOT/"data/round-650-physical-goal-cost-constraint-evaluation-evidence.json").write_bytes(canonical(evidence_out));assert passed==16,json.dumps(evidence_out,indent=2);return 0
if __name__=="__main__":raise SystemExit(main())
