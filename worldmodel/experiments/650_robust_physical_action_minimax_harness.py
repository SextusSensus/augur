from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.robust_physical_action_minimax import RobustPhysicalMinimaxError,compile_robust_physical_minimax
from src.nonlocal_tetrahedral_chain_contract import canonical
P=[ROOT/f"data/round-650-{n}-evidence.json" for n in ("physical-goal-cost-constraint-evaluation","matched-action-causal-effect-attribution","action-conditioned-coupled-transition","action-conditioned-multibody-event-timing","multibody-actuator-action-injection")]
REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";D=ROOT/"examples/round650_embodied_action_planning";A=D/"actuator-action.json";EQ=D/"action-conditioned-event-query.json";TQ=D/"action-conditioned-coupled-transition-query.json";AQ=D/"causal-effect-attribution-query.json";VQ=D/"physical-goal-cost-constraint-query.json";MQ=D/"robust-minimax-selection-query.json"
def compile(q=MQ,g5=P[0]):return compile_robust_physical_minimax(g5,*P[1:],REQ,EX,EV,A,EQ,TQ,AQ,VQ,q)
def main()->int:
 r=compile();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 rec=r["branch_corner_records"];ev=r["branch_robust_evaluations"]
 ck("gate5_lineage_and_receipt_bound",r["gate_5_evidence_identity"]=="04c1fc2200192f9249f28b89c06519d6687e68bf324fe5d304246f4e466cf911" and bool(r["physical_goal_evaluation_receipt_id"]))
 ck("exhaustive_32_corner_policy",r["uncertainty_corner_count"]==32 and {x["corner_index"] for x in rec}==set(range(32)))
 ck("ninety_six_branch_corner_evaluations",r["branch_corner_evaluation_count"]==96 and len(rec)==96)
 ck("all_branches_robust_feasible",r["robust_feasible_branch_ids"]==["reverse","hold","forward"] and all(x["robust_feasible"] for x in ev))
 ck("finite_ordered_cost_intervals",all(math.isfinite(a) and math.isfinite(b) and 0<=a<=b for x in ev for a,b in [x["cost_interval"]]))
 ck("worst_case_ranking",r["worst_case_cost_ranking"]==["forward","hold","reverse"])
 ck("forward_selected",r["selected_branch_id"]=="forward" and r["selection_verdict"]=="select")
 ck("selected_cost_below_cap",r["selected_worst_case_cost"]<=1.2)
 ck("selection_margin_satisfied",r["selection_margin"]>=.05)
 ck("abstention_control",r["abstention_control_minimum_margin"]==1. and r["abstention_control_verdict"]=="abstain")
 ck("all_interval_endpoints_covered",len({(x["target_center_m"][0],x["target_center_m"][1],x["position_weight"],x["control_effort_weight"],x["stabilization_drift_weight"]) for x in rec})==32)
 ck("reported_extrema_equal_records",all(x["cost_interval"]==[min(y["cost"] for y in rec if y["branch_id"]==x["branch_id"]),max(y["cost"] for y in rec if y["branch_id"]==x["branch_id"])] for x in ev))
 ck("advisory_without_dispatch",r["selection_advisory_only"] and not r["action_dispatched"])
 ck("bounded_decision_uncertainty_scope",r["uncertainty_scope"]=="declared_goal_and_decision_weight_intervals_not_learned_physical_uncertainty")
 ck("deterministic_receipt",compile()["robust_physical_minimax_receipt_id"]==r["robust_physical_minimax_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g6-") as td:
  td=Path(td);out=td/"out.json";args=[sys.executable,str(ROOT/"build_robust_physical_minimax.py")]
  names=("gate5","gate4","gate3","gate2","gate1");
  for n,p in zip(names,P):args += ["--"+n,str(p)]
  args += ["--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--action",str(A),"--event-query",str(EQ),"--transition-query",str(TQ),"--attribution-query",str(AQ),"--evaluation-query",str(VQ),"--minimax-query",str(MQ),"--output",str(out)]
  run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(MQ.read_text());attacks=[]
  for mutate in (lambda x:x["uncertainty"].__setitem__("position_weight_interval",[.8,1.1]),lambda x:x.__setitem__("corner_policy","sampled"),lambda x:x.__setitem__("minimum_selection_margin",0),lambda x:x.__setitem__("maximum_selected_worst_case_cost",2),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mutate(z);p=td/f"q{len(attacks)}.json";p.write_bytes(canonical(z))
   try:compile(p);attacks.append(False)
   except (RobustPhysicalMinimaxError,ValueError,OSError):attacks.append(True)
  bad=json.loads(P[0].read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(MQ,bp);attacks.append(False)
  except (RobustPhysicalMinimaxError,ValueError,OSError):attacks.append(True)
  ck("cli_and_query_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["robust_physical_minimax_receipt_id"]==r["robust_physical_minimax_receipt_id"] and all(attacks))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.robust-physical-action-minimax-evidence.v1","round":650,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"robust_physical_minimax_receipt_id":r["robust_physical_minimax_receipt_id"],"gate_5_evidence_identity":r["gate_5_evidence_identity"],"uncertainty_corner_count":32,"branch_corner_evaluation_count":96,"worst_case_cost_ranking":r["worst_case_cost_ranking"],"selected_branch_id":r["selected_branch_id"],"selected_worst_case_cost":r["selected_worst_case_cost"],"selection_margin":r["selection_margin"],"abstention_control_verdict":r["abstention_control_verdict"],"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-robust-physical-action-minimax-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
