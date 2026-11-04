from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
FILES=[ROOT/f"data/{x}" for x in ["round-666-fresh-panda-campaign-reset-evidence.json","round-666-fresh-panda-heldout-collection-evidence.json","round-666-fresh-panda-campaign-role-assembly-evidence.json","round-666-training-calibration-execution-preregistration-evidence.json","round-666-fresh-panda-training-calibration-evidence.json","round-666-blind-evaluation-preregistration-evidence.json","round-666-fresh-panda-blind-evaluation-evidence.json"]];MANIFEST=ROOT/"data/round-666-completion-manifest.json";PROGRESS=ROOT/"data/research-to-product-progress.json"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 m=json.loads(MANIFEST.read_text());p=json.loads(PROGRESS.read_text());rows=[json.loads(x.read_text()) for x in FILES];checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("seven_gate_evidence_files_are_exact",[sha(x) for x in FILES]==m["gate_evidence_sha256"])
 check("all_gate_evidence_is_self_valid",all((lambda u,e:(u.pop("evidence_identity")==hashlib.sha256(canonical(u)).hexdigest()))(dict(e),e) for e in rows))
 check("all_gate_harnesses_pass",all(e["status"]=="pass" for e in rows))
 check("training_runtime_budget_is_exact",m["training"]["models"]==3 and m["training"]["runtime_optimizer_steps"]==3000)
 check("deterministic_training_replay_is_recorded",m["training"]["deterministic_replay"])
 check("calibration_coverage_is_recorded",m["training"]["calibration_episode_coverage"]==.9375)
 check("blind_population_is_exact",m["blind_evaluation"]["heldout_episodes"]==48 and m["blind_evaluation"]["stress_episodes"]==32)
 check("eight_of_nine_result_is_preserved",m["blind_evaluation"]["criteria_passed"]==8 and m["blind_evaluation"]["criteria_total"]==9)
 check("failed_criterion_and_ratio_are_preserved",m["blind_evaluation"]["failed_criterion"]=="hybrid_vs_learned_only_one_step" and m["blind_evaluation"]["hybrid_vs_learned_only_one_step_rmse_ratio"]>1)
 check("negative_verdict_is_not_relabelled_as_acceptance",not m["blind_evaluation"]["accepted"] and m["status"]=="sealed_valid_negative_experiment")
 check("same_campaign_retry_is_forbidden",not m["retry_authorized"])
 check("progress_ledger_is_current",p["through_round"]==666 and p["weighted_completion_percent"]==96.89 and p["categories"][14]["completion"]==85)
 check("registered_test_range_is_exact",m["registered_tests"]=={"first":652,"last":658,"count":7,"passed":7})
 check("next_evidence_requires_a_fresh_campaign",m["next_required_evidence"].startswith("new preregistered campaign with fresh protected targets"))
 check("claim_is_pipeline_validation_not_model_acceptance","pipeline is validated" in m["scientific_claim"] and "no accepted learned-model claim" in m["scientific_claim"])
 check("no_hardware_safety_or_deployment_authority_exists",not m["hardware_dispatch_performed"] and not m["deployment_approved"] and not m["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round666.completion-seal-evidence.v1","round":666,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"completion_manifest_sha256":sha(MANIFEST),"scientific_verdict":m["status"],"weighted_completion_percent":96.89,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-666-completion-seal-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
