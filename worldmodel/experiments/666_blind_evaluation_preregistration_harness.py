from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-666-fresh-panda-training-calibration-evidence.json";TRAINING=ROOT/"data/round-666-fresh-panda-training-calibration.json";CAMPAIGN=ROOT/"data/round-666-fresh-panda-campaign-role-manifest.json";PREREG=ROOT/"data/round-665-panda-push-hybrid-preregistration.json";POLICY=ROOT/"specs/round666_gate6_blind_evaluation_policy.json";SOURCE=ROOT/"src/fresh_panda_blind_evaluation.py";GATE5_ID="b555ba2496321e2f4d10bed98220d33bff88cf9ab563b21a5fba80e45372e0bd";POLICY_SHA="a9abcec9370d6d464b03b586b209291b3d8433c11778991febd76de2b85f8fc9";SOURCE_SHA="19f5e84e79d5515189bd188a3225db227f77501cd5acb39128b464df53ac7c86"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 inputs=(GATE5,TRAINING,CAMPAIGN,PREREG,POLICY,SOURCE);before={str(p):sha(p) for p in inputs};g=json.loads(GATE5.read_text());t=json.loads(TRAINING.read_text());c=json.loads(CAMPAIGN.read_text());p=json.loads(POLICY.read_text());q=json.loads(PREREG.read_text());s=SOURCE.read_text();ast.parse(s);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate5_training_evidence_is_exact",g["evidence_identity"]==p["gate5_evidence_identity"]==GATE5_ID)
 check("frozen_evaluation_policy_is_exact",sha(POLICY)==POLICY_SHA and p["status"]=="frozen-before-heldout-or-stress-target-access")
 check("verified_training_receipt_is_bound",t["training_calibration_receipt_id"]==p["training_calibration_receipt_id"])
 check("evaluation_source_is_exact",sha(SOURCE)==p["evaluation_source_sha256"]==SOURCE_SHA)
 check("heldout_and_stress_are_the_only_roles",p["roles"]==["heldout","stress"])
 check("horizons_one_five_ten_are_frozen",p["horizons"]==[1,5,10])
 check("all_seven_models_and_ablation_are_frozen",p["models"]==["hybrid_residual","analytic_prior","persistence","train_only_linear_residual","learned_only","state_only","action_permutation"])
 check("continuous_contact_and_uncertainty_metrics_are_frozen",p["metrics"]==["coordinate_normalized_rmse","contact_accuracy","contact_balanced_accuracy","episode_uncertainty_coverage"])
 check("action_permutation_is_fixed",p["action_permutation"]=="fixed circular episode shift by one within each role" and "np.roll(permuted_sequences, -1, axis=0)" in s)
 check("acceptance_thresholds_are_retained_and_conjunctive",p["all_acceptance_criteria_required"] and q["acceptance"]["all_criteria_required"] and len(q["acceptance"])==10)
 check("heldout_commitment_remains_sealed",not c["heldout_targets_opened"] and c["target_commitments"]["heldout"]=="bad69c6219cab5b1b10f723d7d8f15618763c234faef6692df6626aa1888a4bf")
 check("stress_commitment_remains_sealed",not c["stress_targets_opened"] and c["target_commitments"]["stress"]=="3e6ef11c97115a3006f188553d496b1754a9720d5f04b1476c349bba5e3c7cd4")
 check("evaluation_is_open_once_without_retry",p["open_once"] and p["retry_count"]==0)
 check("negative_results_must_be_preserved",p["negative_results_preserved"] and "negative_result_no_learned_claim" in s)
 check("evaluation_requires_this_gate_before_target_loading",s.index("Gate 6 evaluation authorization differs")<s.index("with np.load(fresh_dataset_path"))
 check("inputs_are_immutable_and_no_hardware_authority_exists",before=={str(x):sha(x) for x in inputs} and all(not v for v in p["claim_boundary"].values()))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round666.blind-evaluation-preregistration-evidence.v1","round":666,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate5_evidence_identity":GATE5_ID,"policy_sha256":POLICY_SHA,"evaluation_source_sha256":SOURCE_SHA,"heldout_targets_opened":False,"stress_targets_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-666-blind-evaluation-preregistration-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
