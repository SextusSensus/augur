"""Open Round 671 Panda outcomes once after choices are frozen."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from .variable_scene_reasoning_contract import canonical
class MultitaskPandaDecisionEvaluationError(ValueError):pass
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _receipt(v,key):u=dict(v);s=u.pop(key,None);return s==hashlib.sha256(canonical(u)).hexdigest()
def _array_hash(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def execute(root,policy_path,choices_json_path,choices_npz_path,output):
 if output.exists():raise MultitaskPandaDecisionEvaluationError("Round 671 Panda outcomes already opened")
 policy=json.loads(policy_path.read_text());choices=json.loads(choices_json_path.read_text())
 if not _receipt(choices,"panda_preoutcome_choice_receipt_id") or choices["choices_frozen"] is not True or choices["outcomes_opened"] is not False or choices["policy_sha256"]!=_sha(policy_path):raise MultitaskPandaDecisionEvaluationError("preoutcome choices differ")
 if _sha(choices_npz_path)!=choices["choice_artifact"]["sha256"]:raise MultitaskPandaDecisionEvaluationError("choice artifact differs")
 cz=np.load(choices_npz_path)
 for name,row in choices["choice_artifact"]["arrays"].items():
  if list(cz[name].shape)!=row["shape"] or str(cz[name].dtype)!=row["dtype"] or _array_hash(cz[name])!=row["sha256"]:raise MultitaskPandaDecisionEvaluationError("choice array differs")
 outcome=policy["protected_outcomes"]
 if _sha(root/outcome["certificate"])!=outcome["certificate_sha256"] or _sha(root/outcome["artifact"])!=outcome["artifact_sha256"]:raise MultitaskPandaDecisionEvaluationError("protected outcome custody differs")
 oracle=json.loads((root/outcome["certificate"]).read_text());oz=np.load(root/outcome["artifact"])
 for name,row in oracle["artifact"]["arrays"].items():
  if list(oz[name].shape)!=row["shape"] or str(oz[name].dtype)!=row["dtype"] or _array_hash(oz[name])!=row["sha256"]:raise MultitaskPandaDecisionEvaluationError("protected outcome array differs")
 if not np.array_equal(cz["episode_seed"],oz["episode_seed"]) or not np.array_equal(cz["role_code"],oz["role_code"]):raise MultitaskPandaDecisionEvaluationError("choice/outcome scene identity differs")
 distance=oz["goal_distance"];success=oz["success"];violation=oz["constraint_violation"];oracle_choice=np.argmin(np.where(violation,np.inf,distance),axis=1);results={}
 def metrics(indices,choice):
  rows=np.arange(len(indices));valid=choice>=0;selected_distance=np.full(len(indices),np.nan);selected_success=np.zeros(len(indices),bool);selected_violation=np.zeros(len(indices),bool);selected_distance[valid]=distance[indices[valid],choice[valid]];selected_success[valid]=success[indices[valid],choice[valid]];selected_violation[valid]=violation[indices[valid],choice[valid]];oracle_distance=distance[indices,oracle_choice[indices]]
  return {"mean_goal_distance_metres":float(np.nanmean(selected_distance)),"success_rate":float(np.mean(selected_success)),"constraint_violation_rate":float(np.mean(selected_violation)),"mean_regret_metres":float(np.nanmean(selected_distance-oracle_distance)),"abstention_fraction":float(np.mean(~valid))}
 for name,row in policy["roles"].items():
  ix=np.flatnonzero(cz["role_code"]==row["code"]);shared=metrics(ix,cz["shared_choice"][ix]);analytic=metrics(ix,cz["analytic_choice"][ix]);hybrid=metrics(ix,cz["hybrid_choice"][ix]);oracle_m=metrics(ix,oracle_choice[ix]);results[name]={"scene_count":len(ix),"shared_ensemble":shared,"analytic":analytic,"hybrid":hybrid,"oracle":oracle_m,"learned_utilization_fraction":float(np.mean(cz["learned_eligible"][ix])),"analytic_fallback_fraction":float(np.mean(~cz["learned_eligible"][ix]&~cz["abstained"][ix])),"abstention_fraction":float(np.mean(cz["abstained"][ix]))}
 a=policy["acceptance"];nom=results["nominal_decision_heldout"];lat=results["latent_shift_decision_heldout"];stress=results["stress"]
 def ratio(left,right):return left/right if right>0 else (1. if left==0 else float("inf"))
 criteria={"nominal_distance_ratio":ratio(nom["hybrid"]["mean_goal_distance_metres"],nom["analytic"]["mean_goal_distance_metres"])<=a["nominal_hybrid_mean_distance_ratio_vs_analytic_max"],"nominal_success_advantage":nom["hybrid"]["success_rate"]-nom["analytic"]["success_rate"]>=a["nominal_hybrid_success_advantage_min"],"latent_distance_ratio":ratio(lat["hybrid"]["mean_goal_distance_metres"],lat["analytic"]["mean_goal_distance_metres"])<=a["latent_hybrid_mean_distance_ratio_vs_analytic_max"],"latent_success_advantage":lat["hybrid"]["success_rate"]-lat["analytic"]["success_rate"]>=a["latent_hybrid_success_advantage_min"],"stress_distance_ratio":ratio(stress["hybrid"]["mean_goal_distance_metres"],stress["analytic"]["mean_goal_distance_metres"])<=a["stress_hybrid_mean_distance_ratio_vs_analytic_max"],"stress_fallback_or_abstention":stress["analytic_fallback_fraction"]+stress["abstention_fraction"]>=a["stress_fallback_or_abstention_fraction_min"],"all_roles_constraint_excess":all(row["hybrid"]["constraint_violation_rate"]-row["analytic"]["constraint_violation_rate"]<=a["all_roles_constraint_violation_maximum_excess_vs_analytic"] for row in results.values())};accepted=all(criteria.values());result={"schema":"worldmodel.round671.panda-protected-decision-evaluation.v1","round":671,"gate":9,"stage":"protected_outcome_evaluation","status":"accepted" if accepted else "rejected_preserved","gate8_prediction_claim_accepted":False,"policy_sha256":_sha(policy_path),"panda_preoutcome_choice_receipt_id":choices["panda_preoutcome_choice_receipt_id"],"choice_artifact_sha256":choices["choice_artifact"]["sha256"],"protected_decision_oracle_receipt_id":oracle["protected_decision_oracle_receipt_id"],"outcome_artifact_sha256":outcome["artifact_sha256"],"choices_frozen_before_outcome_open":True,"historically_fresh_or_blind":False,"outcome_open_count":1,"scene_count":256,"candidate_outcome_count":4096,"role_results":results,"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"raw_outcome_artifact_copied":False,"retuning_performed":False,"retry_count":0,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["panda_decision_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["MultitaskPandaDecisionEvaluationError","execute"]
