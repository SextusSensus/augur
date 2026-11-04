from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical

G6_ID="a93889ddaae0c0c339369ac7101e45d9075241c1fd787c9696da5d9584cdfa78"
G6_RECEIPT="10e17230038041ab0fac2f19ee9e108445271bc4d44711609bd907e955bfde17"
G5_RECEIPT="d78dbe20cfff3eead4232135f99b625748e8eb959d22a37111b2f348e2c4993f"
class RobustIntervalMinimaxSelectionError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise RobustIntervalMinimaxSelectionError("JSON root differs")
 return v
def _verify_evidence(p:Path)->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round654.interval-physical-action-objective-evidence.v1" or v.get("round")!=654 or v.get("gate")!=6 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G6_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise RobustIntervalMinimaxSelectionError("Gate 6 evidence differs")
 return v
def _verify_artifact(p:Path,schema:str,key:str,receipt:str)->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=receipt or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise RobustIntervalMinimaxSelectionError("upstream artifact differs")
 return v
def _expected()->dict[str,Any]:
 return {"schema":"worldmodel.robust-interval-minimax-selection-policy.v1","policy_id":"round654-complete-admissible-action-robust-minimax","round_654_gate6_evidence_identity":G6_ID,"round_654_gate6_objective_receipt_id":G6_RECEIPT,"round_654_gate5_constraint_receipt_id":G5_RECEIPT,"decision_rule":{"method":"minimize_certified_action_cost_upper_bound","required_runner_up_margin":.01,"all_gate5_eligible_actions_required":True,"all_reachable_paths_required":True,"nonfinite_score":"abstain","tie_or_insufficient_margin":"abstain","empty_eligible_set":"abstain"},"interpretation":{"decision_score":"singleton_robust_worst_case_cost","path_cost_hull_overlap_is_not_optimistic_selection":True,"lower_bounds_must_not_determine_winner":True,"deterministic_tie_break_must_not_override_abstention":True},"controls":{"insufficient_margin_probe":.06,"exact_tie_probe":True},"claim_policy":{"selection_is_advisory_only":True,"selection_is_not_proposal":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _decide(rows:list[dict[str,Any]],margin_required:float)->dict[str,Any]:
 if not rows:return {"verdict":"abstain","reason":"empty_eligible_set","selected_action_id":None,"selection_margin":None}
 values=[]
 for x in rows:
  score=x.get("robust_worst_case_cost")
  if not isinstance(score,(int,float)) or isinstance(score,bool) or not math.isfinite(score):return {"verdict":"abstain","reason":"nonfinite_score","selected_action_id":None,"selection_margin":None}
  values.append({"action_id":x["action_id"],"robust_worst_case_cost":float(score)})
 values.sort(key=lambda z:(z["robust_worst_case_cost"],z["action_id"]))
 if len(values)<2:return {"verdict":"abstain","reason":"unresolved_runner_up","selected_action_id":None,"selection_margin":None,"ranking":values}
 gap=values[1]["robust_worst_case_cost"]-values[0]["robust_worst_case_cost"]
 if gap<margin_required:return {"verdict":"abstain","reason":"tie_or_insufficient_margin","selected_action_id":None,"selection_margin":gap,"ranking":values}
 return {"verdict":"select","reason":"robust_runner_up_margin_certified","selected_action_id":values[0]["action_id"],"selection_margin":gap,"ranking":values}
def compile_robust_interval_minimax_selection(g6e_path:Path,objectives_path:Path,constraints_path:Path,policy_path:Path)->dict[str,Any]:
 ev=_verify_evidence(g6e_path);obj=_verify_artifact(objectives_path,"worldmodel.interval-physical-action-objective-certificate.v1","interval_physical_action_objective_receipt_id",G6_RECEIPT);con=_verify_artifact(constraints_path,"worldmodel.terminal-reachable-cell-constraint-certificate.v1","terminal_reachable_cell_constraint_receipt_id",G5_RECEIPT);q=_load(policy_path)
 if q!=_expected():raise RobustIntervalMinimaxSelectionError("selection policy differs")
 if ev.get("interval_physical_action_objective_receipt_id")!=G6_RECEIPT or obj.get("round_654_gate5_constraint_receipt_id")!=G5_RECEIPT or obj.get("eligible_action_count")!=len(con.get("eligible_action_ids",[])) or not obj.get("all_eligible_actions_and_paths_evaluated") or obj.get("total_path_objective_count")!=435:raise RobustIntervalMinimaxSelectionError("complete eligible objective set differs")
 action_ids=[x["action_id"] for x in obj["action_objectives"]]
 if action_ids!=con["eligible_action_ids"] or len(set(action_ids))!=len(action_ids):raise RobustIntervalMinimaxSelectionError("eligible action identity differs")
 for x in obj["action_objectives"]:
  if x["path_objective_count"]!=len(x["path_objectives"]) or x["robust_worst_case_cost"]!=x["action_total_cost_hull"][1]:raise RobustIntervalMinimaxSelectionError("robust action score differs")
 normal=_decide(obj["action_objectives"],q["decision_rule"]["required_runner_up_margin"]);strict=_decide(obj["action_objectives"],q["controls"]["insufficient_margin_probe"]);tie_rows=[dict(x) for x in obj["action_objectives"]];tie_rows[1]["robust_worst_case_cost"]=tie_rows[2]["robust_worst_case_cost"];tie=_decide(tie_rows,q["decision_rule"]["required_runner_up_margin"])
 if normal.get("verdict")!="select" or normal.get("selected_action_id")!="forward" or strict.get("verdict")!="abstain" or tie.get("verdict")!="abstain":raise RobustIntervalMinimaxSelectionError("frozen minimax outcome differs")
 pairwise=[]
 for i,a in enumerate(normal["ranking"]):
  for b in normal["ranking"][i+1:]:pairwise.append({"better_action_id":a["action_id"],"worse_action_id":b["action_id"],"robust_cost_gap":b["robust_worst_case_cost"]-a["robust_worst_case_cost"]})
 out={"schema":"worldmodel.robust-interval-minimax-selection-certificate.v1","status":"robust_action_selected_advisory_only","round_654_gate6_evidence_identity":ev["evidence_identity"],"round_654_gate6_objective_receipt_id":obj["interval_physical_action_objective_receipt_id"],"round_654_gate5_constraint_receipt_id":con["terminal_reachable_cell_constraint_receipt_id"],"policy_id":q["policy_id"],"eligible_action_ids":action_ids,"eligible_action_count":len(action_ids),"total_path_objective_count":obj["total_path_objective_count"],"decision_score_semantics":q["interpretation"]["decision_score"],"required_runner_up_margin":q["decision_rule"]["required_runner_up_margin"],"robust_ranking":normal["ranking"],"pairwise_robust_cost_gaps":pairwise,"selected_action_id":normal["selected_action_id"],"selection_margin":normal["selection_margin"],"selection_verdict":normal["verdict"],"selection_reason":normal["reason"],"insufficient_margin_control":strict,"exact_tie_control":tie,"action_selection_executed":True,"selection_advisory_only":True,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["robust_interval_minimax_selection_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
