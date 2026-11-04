from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_state_receding_horizon import FreshStateReplanningError,compile_fresh_state_replan
from src.nonlocal_tetrahedral_chain_contract import canonical
D=ROOT/"examples/round650_embodied_action_planning";G=[ROOT/f"data/round-650-{n}-evidence.json" for n in ("robust-physical-action-minimax","physical-goal-cost-constraint-evaluation","matched-action-causal-effect-attribution","action-conditioned-coupled-transition","action-conditioned-multibody-event-timing","multibody-actuator-action-injection")];REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";FILES=[D/x for x in ("actuator-action.json","action-conditioned-event-query.json","action-conditioned-coupled-transition-query.json","causal-effect-attribution-query.json","physical-goal-cost-constraint-query.json","robust-minimax-selection-query.json","fresh-state-replanning-query.json")]
def compile(q=FILES[-1],g6=G[0]):return compile_fresh_state_replan(g6,*G[1:],REQ,EX,EV,*FILES[:-1],q)
def main()->int:
 r=compile();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ev=r["feedback_branch_evaluations"];by={x["branch_id"]:x for x in ev};rec=r["branch_corner_records"]
 ck("gate6_lineage_and_receipt_bound",r["gate_6_evidence_identity"]=="439142fd34e786a5970a440bd5ecbb29d38060125aa10d6d276178177bd21ac6" and bool(r["robust_physical_minimax_receipt_id"]))
 ck("strictly_newer_fresh_state",r["fresh_state_sequence"]==r["prior_state_sequence"]+1)
 ck("fresh_observation_within_age_bound",0<=r["observation_age_s"]<=.02)
 ck("nonzero_measurement_residual",r["measurement_residual_norm_m"]>0)
 ck("prior_forward_plan_bound",r["prior_selected_branch_id"]=="forward")
 ck("fresh_plan_revised_to_hold",r["replanned_branch_id"]=="hold" and r["plan_revised"])
 ck("revision_margin_satisfied",r["replan_margin"]>=.05)
 ck("fresh_minimax_ranking",r["worst_case_cost_ranking"]==["hold","forward","reverse"])
 ck("exhaustive_feedback_corner_count",r["uncertainty_corner_count"]==32 and len({x["corner_index"] for x in rec})==32)
 ck("ninety_six_feedback_evaluations",r["branch_corner_evaluation_count"]==len(rec)==96)
 ck("finite_robust_costs",all(math.isfinite(x["cost"]) and x["cost"]>=0 for x in rec))
 ck("hold_reanchored_to_observation",by["hold"]["feedback_updated_center_m"]==[.461,.460,.250] and by["hold"]["feedback_updated_velocity_m_s"]==[20.,20.,-40.])
 ck("first_action_proposal_only",r["execute_first_action_only"] and r["action_proposal_only"] and not r["action_dispatched"])
 ck("surrogate_scope_disclosed",r["feedback_model_scope"]=="local_branch_increment_surrogate_reanchored_to_fresh_observation" and not r["fresh_contact_geometry_revalidated"])
 ck("deterministic_receipt",compile()["fresh_state_replan_receipt_id"]==r["fresh_state_replan_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g7-") as td:
  td=Path(td);out=td/"o.json";args=[sys.executable,str(ROOT/"build_fresh_state_replan.py")]
  for n,p in zip(("gate6","gate5","gate4","gate3","gate2","gate1"),G):args += ["--"+n,str(p)]
  for n,p in zip(("action","event-query","transition-query","attribution-query","evaluation-query","minimax-query","replan-query"),FILES):args += ["--"+n,str(p)]
  args += ["--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(FILES[-1].read_text());att=[]
  for mut in (lambda x:x["fresh_observation"].__setitem__("state_sequence",40),lambda x:x["fresh_observation"].__setitem__("valid",False),lambda x:x.__setitem__("evaluation_timestamp_s",12.6),lambda x:x.__setitem__("feedback_update","stale"),lambda x:x.__setitem__("expected_replanned_branch_id","forward"),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (FreshStateReplanningError,ValueError,OSError):att.append(True)
  bad=json.loads(G[0].read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(FILES[-1],bp);att.append(False)
  except (FreshStateReplanningError,ValueError,OSError):att.append(True)
  ck("cli_and_freshness_policy_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["fresh_state_replan_receipt_id"]==r["fresh_state_replan_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.fresh-state-receding-horizon-evidence.v1","round":650,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_state_replan_receipt_id":r["fresh_state_replan_receipt_id"],"gate_6_evidence_identity":r["gate_6_evidence_identity"],"prior_selected_branch_id":r["prior_selected_branch_id"],"replanned_branch_id":r["replanned_branch_id"],"plan_revised":r["plan_revised"],"replan_margin":r["replan_margin"],"measurement_residual_norm_m":r["measurement_residual_norm_m"],"uncertainty_corner_count":32,"branch_corner_evaluation_count":96,"fresh_contact_geometry_revalidated":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-fresh-state-receding-horizon-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
