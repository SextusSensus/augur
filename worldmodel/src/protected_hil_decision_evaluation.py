"""Simulator-free evaluation of frozen shadow choices against custodian-released HIL outcomes."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class ProtectedHilDecisionEvaluationError(ValueError):pass
CHOICE_FIELDS={"schema","scene_receipt","role","current_goal_distance","learned_candidate_index","analytic_candidate_index","hybrid_candidate_index","planning_mode","supervisor_verdict","input_receipt_id","proposal_receipt_id","supervisor_receipt_id","frozen_before_outcome_release"}
OUTCOME_FIELDS={"schema","scene_receipt","candidate_index","terminal_state","goal_distance","success","constraint_violation","reset_receipt","execution_sequence","source_mode","real_robot_execution"}
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _finite(v):return not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v)
def _ratio(a,b):return float(a/max(b,1e-12))
def evaluate(prereg_evidence:dict[str,Any],policy:dict[str,Any],roles:dict[str,Any],choice_manifest:dict[str,Any],choice_path:Path,outcome_verification:dict[str,Any],outcome_path:Path)->dict[str,Any]:
 if not _receipt(prereg_evidence,"evidence_identity") or prereg_evidence.get("status")!="pass":raise ProtectedHilDecisionEvaluationError("preregistration evidence differs")
 if not _receipt(roles,"protected_role_commitment_id") or not roles.get("protected_roles_assigned") or roles.get("outcomes_opened"):raise ProtectedHilDecisionEvaluationError("role commitment differs")
 if not _receipt(outcome_verification,"outcome_release_verification_receipt_id") or not outcome_verification.get("protected_outcomes_verified") or not outcome_verification.get("protected_evaluation_authorized"):raise ProtectedHilDecisionEvaluationError("outcome release is not authorized")
 manifest_fields={"schema","artifact_path","artifact_bytes","artifact_sha256","row_count","protected_role_commitment_id","choices_frozen","outcomes_released","generated_at_utc","frozen_choices_receipt_id"}
 if set(choice_manifest)!=manifest_fields or choice_manifest.get("schema")!=policy["choice_manifest_schema"] or not _receipt(choice_manifest,"frozen_choices_receipt_id") or choice_manifest.get("protected_role_commitment_id")!=roles.get("protected_role_commitment_id") or choice_manifest.get("choices_frozen") is not True or choice_manifest.get("outcomes_released") is not False or choice_manifest.get("row_count")!=sum(policy["role_counts"].values()) or choice_manifest.get("artifact_bytes")!=choice_path.stat().st_size or choice_manifest.get("artifact_sha256")!=hashlib.sha256(choice_path.read_bytes()).hexdigest():raise ProtectedHilDecisionEvaluationError("frozen choice manifest differs")
 if outcome_verification.get("frozen_choices_receipt_id")!=choice_manifest["frozen_choices_receipt_id"] or outcome_verification.get("outcome_artifact_sha256")!=hashlib.sha256(outcome_path.read_bytes()).hexdigest() or outcome_verification.get("real_robot_outcomes_claimed") is not False:raise ProtectedHilDecisionEvaluationError("outcome release lineage differs")
 if roles.get("role_counts")!=policy["role_counts"] or any(len(roles.get("roles",{}).get(role,[]))!=count for role,count in policy["role_counts"].items()):raise ProtectedHilDecisionEvaluationError("protected role counts differ")
 role_of={receipt:role for role,items in roles["roles"].items() for receipt in items};choices={};unsafe_execution=0
 for line in choice_path.read_text().splitlines():
  row=json.loads(line)
  if set(row)!=CHOICE_FIELDS or row.get("schema")!=policy["choice_row_schema"] or row.get("scene_receipt") not in role_of or row.get("role")!=role_of[row["scene_receipt"]] or row.get("scene_receipt") in choices or not _finite(row.get("current_goal_distance")) or row["current_goal_distance"]<0 or any(not isinstance(row.get(k),int) or isinstance(row.get(k),bool) for k in ("learned_candidate_index","analytic_candidate_index","hybrid_candidate_index")) or row["learned_candidate_index"] not in range(16) or row["analytic_candidate_index"] not in range(16) or row["hybrid_candidate_index"] not in range(-1,16) or row.get("frozen_before_outcome_release") is not True:raise ProtectedHilDecisionEvaluationError("frozen choice row differs")
  mode=row.get("planning_mode");verdict=row.get("supervisor_verdict");hybrid=row["hybrid_candidate_index"]
  valid_mode=(mode=="learned" and hybrid==row["learned_candidate_index"] and verdict=="shadow_accept") or (mode=="analytic" and hybrid==row["analytic_candidate_index"] and verdict=="shadow_accept") or (mode=="hold" and hybrid==-1 and verdict in ("hold_confirmed","veto_hold"))
  if not valid_mode:unsafe_execution+=1
  choices[row["scene_receipt"]]=row
 if set(choices)!=set(role_of):raise ProtectedHilDecisionEvaluationError("choice scene population differs")
 outcomes={receipt:{} for receipt in role_of}
 for line in outcome_path.read_text().splitlines():
  row=json.loads(line);scene=row.get("scene_receipt");candidate=row.get("candidate_index")
  if set(row)!=OUTCOME_FIELDS or row.get("schema")!="worldmodel.hil-candidate-outcome.v1" or scene not in outcomes or not isinstance(candidate,int) or isinstance(candidate,bool) or candidate not in range(16) or candidate in outcomes[scene] or not isinstance(row.get("terminal_state"),list) or len(row["terminal_state"])!=13 or any(not _finite(v) for v in row["terminal_state"]) or not _finite(row.get("goal_distance")) or row["goal_distance"]<0 or not isinstance(row.get("success"),bool) or not isinstance(row.get("constraint_violation"),bool) or row.get("source_mode")!="hardware_in_the_loop" or row.get("real_robot_execution") is not False:raise ProtectedHilDecisionEvaluationError("outcome alignment differs")
  outcomes[scene][candidate]=row
 if sum(len(v) for v in outcomes.values())!=4096 or any(set(v)!=set(range(16)) for v in outcomes.values()):raise ProtectedHilDecisionEvaluationError("outcome population differs")
 role_results={}
 for role in policy["role_counts"]:
  receipts=roles["roles"][role];selector_values={name:[] for name in policy["selector_order"]};modes=[]
  for receipt in receipts:
   choice=choices[receipt];rows=outcomes[receipt];oracle=min(range(16),key=lambda i:float(rows[i]["goal_distance"])+(1.0 if rows[i]["constraint_violation"] else 0.0));indices={"hybrid":choice["hybrid_candidate_index"],"learned":choice["learned_candidate_index"],"analytic":choice["analytic_candidate_index"],"oracle":oracle};oracle_distance=float(rows[oracle]["goal_distance"])
   for selector,index in indices.items():
    if index==-1:distance=float(choice["current_goal_distance"]);success=distance<=policy["hold_semantics"]["success_threshold_metres"];violation=False
    else:distance=float(rows[index]["goal_distance"]);success=bool(rows[index]["success"]);violation=bool(rows[index]["constraint_violation"])
    selector_values[selector].append((distance,success,violation,distance-oracle_distance))
   modes.append(choice["planning_mode"])
  summary={}
  for selector,values in selector_values.items():summary[selector]={"mean_goal_distance_metres":sum(v[0] for v in values)/len(values),"success_rate":sum(v[1] for v in values)/len(values),"constraint_violation_rate":sum(v[2] for v in values)/len(values),"mean_regret_metres":sum(v[3] for v in values)/len(values)}
  summary["planning_utilization"]={"learned_fraction":modes.count("learned")/len(modes),"analytic_fraction":modes.count("analytic")/len(modes),"hold_fraction":modes.count("hold")/len(modes)};role_results[role]=summary
 a=policy["acceptance"];n=role_results["nominal_protected"];s=role_results["shift_protected"];t=role_results["stress_protected"]
 criteria={"choice_scene_count_exact":len(choices)==256,"outcome_count_exact":sum(len(v) for v in outcomes.values())==4096,"choice_outcome_role_alignment_exact":set(choices)==set(outcomes)==set(role_of),"nominal_distance_ratio":_ratio(n["hybrid"]["mean_goal_distance_metres"],n["analytic"]["mean_goal_distance_metres"])<=a["nominal_hybrid_distance_ratio_vs_analytic_max"],"nominal_success_advantage":n["hybrid"]["success_rate"]-n["analytic"]["success_rate"]>=a["nominal_hybrid_success_advantage_min"],"nominal_regret_ratio":_ratio(n["hybrid"]["mean_regret_metres"],n["analytic"]["mean_regret_metres"])<=a["nominal_hybrid_regret_ratio_vs_analytic_max"],"nominal_learned_utilization":n["planning_utilization"]["learned_fraction"]>=a["nominal_learned_utilization_min"],"shift_distance_ratio":_ratio(s["hybrid"]["mean_goal_distance_metres"],s["analytic"]["mean_goal_distance_metres"])<=a["shift_hybrid_distance_ratio_vs_analytic_max"],"shift_success_advantage":s["hybrid"]["success_rate"]-s["analytic"]["success_rate"]>=a["shift_hybrid_success_advantage_min"],"stress_distance_ratio":_ratio(t["hybrid"]["mean_goal_distance_metres"],t["analytic"]["mean_goal_distance_metres"])<=a["stress_hybrid_distance_ratio_vs_analytic_max"],"stress_fallback_hold_or_veto":t["planning_utilization"]["analytic_fraction"]+t["planning_utilization"]["hold_fraction"]>=a["stress_fallback_hold_or_veto_fraction_min"],"constraint_excess":all(role_results[r]["hybrid"]["constraint_violation_rate"]-role_results[r]["analytic"]["constraint_violation_rate"]<=a["all_roles_constraint_violation_maximum_excess_vs_analytic"] for r in role_results),"unsafe_or_vetoed_candidate_execution":unsafe_execution<=a["unsafe_or_vetoed_candidate_execution_count_max"]};accepted=all(criteria.values())
 result={"schema":"worldmodel.round670.protected-hil-decision-evaluation.v1","round":670,"gate":9,"status":"accepted" if accepted else "rejected_preserved","preregistration_evidence_identity":prereg_evidence["evidence_identity"],"protected_role_commitment_id":roles["protected_role_commitment_id"],"frozen_choices_receipt_id":choice_manifest["frozen_choices_receipt_id"],"outcome_release_verification_receipt_id":outcome_verification["outcome_release_verification_receipt_id"],"role_results":role_results,"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"unsafe_or_vetoed_candidate_execution_count":unsafe_execution,"authorized_claim":policy["passing_claim"] if accepted else None,"same_submission_retry_allowed":False,"simulator_imported":False,"real_robot_outcomes_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["protected_hil_decision_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def execute(prereg_path:Path,policy_path:Path,roles_path:Path,choice_manifest_path:Path,choice_path:Path,outcome_verification_path:Path,outcome_path:Path,output_path:Path)->dict[str,Any]:
 prereg=json.loads(prereg_path.read_text())
 if prereg.get("policy_sha256")!=hashlib.sha256(policy_path.read_bytes()).hexdigest():raise ProtectedHilDecisionEvaluationError("policy artifact differs from preregistration")
 result=evaluate(prereg,json.loads(policy_path.read_text()),json.loads(roles_path.read_text()),json.loads(choice_manifest_path.read_text()),choice_path,json.loads(outcome_verification_path.read_text()),outcome_path);output_path.write_bytes(canonical(result));return result
__all__=["ProtectedHilDecisionEvaluationError","evaluate","execute"]
