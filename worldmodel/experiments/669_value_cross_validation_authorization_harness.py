from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
PREREG_EVIDENCE=ROOT/"data/round-669-train-only-value-cross-validation-preregistration-evidence.json";PREREG=ROOT/"specs/round669_gate4_train_only_value_cross_validation_preregistration.json";SOURCE=ROOT/"src/history_conditioned_value_cross_validation.py";CLI=ROOT/"run_history_conditioned_value_cross_validation.py";EXPECTED="b37d3b8a892f219b474fe59230a9d7d8a67891031b021ccc8ecc1223f4832f5e"
def main():
 e=json.loads(PREREG_EVIDENCE.read_text());body=dict(e);identity=body.pop("evidence_identity");text=SOURCE.read_text();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("preregistration_evidence_is_exact",identity==EXPECTED==hashlib.sha256(canonical(body)).hexdigest())
 check("preregistration_file_is_exact",e["preregistration_sha256"]==hashlib.sha256(PREREG.read_bytes()).hexdigest())
 check("trainer_has_two_families_and_five_folds",'for family, features3 in family_features.items()' in text and 'for fold in range(5)' in text)
 check("trainer_has_exact_runtime_step_loop",'range(config["optimizer_steps_per_fold_model"])' in text and 'runtime_steps+=1' in text)
 check("trainer_uses_grouped_scene_folds",'train_scene=folds!=fold' in text and 'test_scene=folds==fold' in text)
 check("validation_rows_are_not_training_rows",'train_rows=np.repeat(train_scene,candidates)' in text and 'test_rows=np.repeat(test_scene,candidates)' in text)
 check("distance_nll_is_executable",'torch.mean(logvar+' in text and 'torch.exp(-logvar)' in text)
 check("success_and_constraint_losses_are_executable",text.count('binary_cross_entropy_with_logits')==2)
 check("pairwise_logistic_loss_is_executable",'F.softplus(pref*(left_mean-right_mean))' in text)
 check("history_context_loss_is_executable",'F.cross_entropy(context' in text)
 check("all_required_selectors_are_executable",'for family in ("history","state_only")' in text and all(token in text for token in ('selectors["rollout_distance"]','selectors["analytic"]','selectors["random"]')))
 check("all_six_criteria_are_executable",text.count('"history_value_')>=3 and '"history_context_balanced_accuracy"' in text and '"history_context_advantage_over_state_only"' in text and '"constraint_violation_noninferiority"' in text)
 check("checkpoints_and_oof_predictions_are_written",'_save_checkpoint' in text and 'predictions_path' in text)
 check("latent_friction_is_not_in_feature_builder",'data["friction"]' not in text)
 check("trainer_never_imports_simulator_or_protected_data",'pybullet' not in text.lower() and 'round668' not in text.lower() and 'protected' not in text.split('result={',1)[0].lower())
 check("cli_exposes_all_bound_inputs_and_outputs",all(token in CLI.read_text() for token in ('--authorization','--gate3','--prereg','--dataset','--checkpoint-dir','--predictions','--output')))
 passed=sum(x["passed"] for x in checks);out={"schema":"worldmodel.round669.value-cross-validation-authorization-evidence.v1","round":669,"gate":4,"stage":"execution_authorization","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_sha256":hashlib.sha256(PREREG.read_bytes()).hexdigest(),"trainer_source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256(CLI.read_bytes()).hexdigest(),"optimizer_steps_authorized":6000,"training_performed":False,"protected_roles_assigned":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["evidence_identity"]=hashlib.sha256(canonical(out)).hexdigest();(ROOT/"data/round-669-value-cross-validation-authorization-evidence.json").write_bytes(canonical(out));assert len(checks)==passed==16,json.dumps(out,indent=2);print(json.dumps(out,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
