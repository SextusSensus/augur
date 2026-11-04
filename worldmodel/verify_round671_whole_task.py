from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from src.multitask_whole_task_evaluation import MultitaskWholeTaskEvaluationError,execute
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
RESULT=ROOT/"data/round-671-whole-task-protected-evaluation.json"
EVIDENCE=ROOT/"data/round-671-whole-task-protected-evaluation-evidence.json"
POLICY=ROOT/"specs/round671_gate8_whole_task_protected_evaluation_policy.json"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def valid(v,key):u=dict(v);stored=u.pop(key,None);return stored==hashlib.sha256(canonical(u)).hexdigest()
def main():
 r=json.loads(RESULT.read_text());p=json.loads(POLICY.read_text());original=sha(RESULT);checks=[]
 def c(name,value):checks.append({"name":name,"passed":bool(value)})
 c("certificate_is_content_addressed",valid(r,"whole_task_evaluation_receipt_id"))
 c("predecessor_rejection_is_preserved",r["predecessor_within_domain_evidence_identity"]==p["predecessor_within_domain_evidence_identity"] and r["predecessor_verdict"]=="rejected_preserved")
 c("role_opens_once",r["role"]==p["role"] and r["role_open_count"]==1)
 c("population_is_exact",r["episode_count"]==50 and r["example_count"]==19950)
 c("all_four_partitions_are_exact",set(r["partition_metrics"])=={x["source_role"] for x in p["partitions"]} and all(r["partition_metrics"][x["source_role"]]["episode_count"]==x["episode_count"] and r["partition_metrics"][x["source_role"]]["example_count"]==x["example_count"] for x in p["partitions"]))
 c("models_and_rollouts_are_exact",set(r["metrics"])=={"shared_ensemble","shared_state_only","persistence","action_permuted_primary"} and set(r["rollouts"])=={str(x) for x in p["rollout_horizons"]})
 nums=[v[q] for v in r["metrics"].values() for q in ("normalized_rmse","normalized_mae")]+[v[q] for h in r["rollouts"].values() for v in h.values() for q in ("normalized_rmse","normalized_mae")]
 c("all_metrics_are_finite_nonnegative",all(math.isfinite(x) and x>=0 for x in nums))
 m=r["metrics"];expected={"beats_persistence":m["shared_ensemble"]["normalized_rmse"]<=p["acceptance"]["shared_rmse_fraction_of_persistence_max"]*m["persistence"]["normalized_rmse"],"action_permutation_increases_error":m["action_permuted_primary"]["normalized_rmse"]>=(1+p["acceptance"]["action_permutation_rmse_increase_min"])*m["shared_ensemble"]["normalized_rmse"]}
 c("criteria_recompute_exactly",r["criteria"]==expected and r["accepted"]==all(expected.values()))
 c("negative_transfer_is_preserved",expected=={"beats_persistence":False,"action_permutation_increases_error":False} and r["status"]=="rejected_preserved")
 c("no_false_conformal_claim",r["formal_conformal_coverage_claim"] is False)
 c("no_historical_model_or_refit",r["historical_insertion_model_used"] is False and r["normalization_refit"] is False)
 c("no_retry_retuning_or_raw_targets",r["retry_count"]==0 and r["retuning_performed"] is False and r["raw_target_artifact_emitted"] is False)
 c("later_roles_remain_closed",r["whole_embodiment_holdout_opened"] is False and r["stress_opened"] is False)
 c("no_training_or_physical_authority",r["training_executed"] is False and r["hardware_dispatch_performed"] is False and r["deployment_approved"] is False and r["physical_execution_authorized"] is False)
 failed=False
 try:execute(ROOT,ROOT/"data/round-671-within-domain-protected-evaluation-evidence.json",POLICY,ROOT/"specs/round671_gate3_native_shared_representation.json",ROOT/"data/round671-development-tensors",ROOT/"data/round671-multitask-models",RESULT)
 except MultitaskWholeTaskEvaluationError as e:failed=str(e)=="whole-task role already opened"
 c("second_open_fails_without_mutation",failed and sha(RESULT)==original)
 e={"schema":"worldmodel.round671.whole-task-protected-evaluation-evidence.v1","round":671,"gate":8,"stage":"whole_task_holdout","status":"pass" if all(x["passed"] for x in checks) else "fail","evaluation_verdict":r["status"],"evaluation_accepted":r["accepted"],"predecessor_within_domain_evidence_identity":r["predecessor_within_domain_evidence_identity"],"whole_task_evaluation_receipt_id":r["whole_task_evaluation_receipt_id"],"evaluation_certificate_sha256":original,"policy_sha256":sha(POLICY),"implementation_sha256":sha(ROOT/"src/multitask_whole_task_evaluation.py"),"cli_sha256":sha(ROOT/"evaluate_round671_whole_task.py"),"episode_count":r["episode_count"],"example_count":r["example_count"],"retry_count":0,"retuning_performed":False,"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();EVIDENCE.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
