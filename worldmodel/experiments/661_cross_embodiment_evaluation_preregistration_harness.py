from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.cross_embodiment_evaluation_preregistration import CrossEmbodimentEvaluationPreregistrationError,compile_cross_embodiment_evaluation_preregistration
from src.typed_token_dynamics import build_typed_token_dynamics,typed_token_dynamics_manifest
from src.variable_scene_reasoning_contract import canonical

G4E=ROOT/"data/round-661-shared-typed-transition-tensorization-evidence.json";G4C=ROOT/"data/round-661-shared-typed-transition-tensorization-certificate.json";POLICY=ROOT/"specs/round661_gate5_cross_embodiment_evaluation_policy.json";ARCH=ROOT/"src/typed_token_dynamics.py";BUNDLE=ROOT/"data/round-661-shared-typed-transition-tensors"

def build(gate4:G4E=G4E,policy:Path=POLICY,arch:Path=ARCH,bundle:Path=BUNDLE):return compile_cross_embodiment_evaluation_preregistration(gate4,G4C,policy,arch,bundle)
def refused(function):
    try:function();return False
    except (CrossEmbodimentEvaluationPreregistrationError,ValueError,OSError,KeyError):return True

def main()->int:
    inputs=[G4E,G4C,POLICY,ARCH,*sorted(BUNDLE.glob("*.npy"))];before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};result=build();checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    check("gate4_typed_tensorization_lineage_is_exact",result["gate4_evidence_identity"]=="9effec988c3141fab0ed7b0cb7fb3a2ea4e2f7f0cbc7cd36e70cc168ff304f35" and result["shared_typed_tensorization_receipt_id"]=="5da999f7cdb017999d52eefc1b027df6058479d5bc8146f166031e186280a3d2")
    check("policy_and_architecture_source_bytes_are_frozen",result["policy_sha256"]=="9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239" and result["architecture_source_sha256"]=="e30f8d6a34f56a3e1253ad65c6104e246a0d93d323dababa9ec17a2f8b8726f0")
    manifest=typed_token_dynamics_manifest();conditioned=build_typed_token_dynamics(state_only=False);state_only=build_typed_token_dynamics(state_only=True)
    check("conditioned_and_state_only_architectures_are_matched_and_bounded",sum(p.numel() for p in conditioned.parameters())==sum(p.numel() for p in state_only.parameters())==manifest["conditioned_trainable_parameters"]==17697<18000 and manifest["state_only_difference"]=="action_tokens_are_attention_masked" and conditioned.state_only is False and state_only.state_only is True)
    check("normalization_uses_source_only_or_fixed_physical_scales",result["normalization"]["aloha_input"].endswith("source_train_only") and not result["normalization"]["droid_statistics_fitted"] and result["normalization"]["normalization_frozen_before_droid_target_opening"])
    source=result["source_training"];check("source_training_is_two_fixed_single_seed_aloha_only_models",source["only_role"]=="aloha_source_train" and source["models"]==["action_conditioned","state_only_ablation"] and source["selection"]=="none_fixed_single_seed" and source["total_optimizer_steps"]==1100 and source["droid_data_forbidden"])
    calibration=result["zero_shot_calibration"];check("zero_shot_calibration_is_one_open_over_eight_whole_episodes",calibration["role"]=="droid_calibration" and calibration["episode_count"]==8 and calibration["transition_count"]==2826 and calibration["open_count"]==1)
    check("episode_conformal_rank_and_assumptions_are_mathematically_valid",result["conformal_order_statistic_rank"]==8 and calibration["whole_episode_conformal"]["miscoverage_alpha"]==0.2 and len(calibration["whole_episode_conformal"]["assumptions"])==3)
    check("baselines_and_action_interventions_are_frozen",set(result["baselines"])=={"persistence","target_train_servo","source_state_only","target_state_only_specialist"} and result["metrics"]["interventions"]==["conditioned_vs_state_only","conditioned_vs_within_episode_action_permutation"])
    check("native_groups_and_multistep_horizons_are_frozen",result["metrics"]["one_step"]["native_groups"]=={"translation_metres":[0,1,2],"orientation_wrapped_radians":[3,4,5],"gripper_normalized":[6]} and result["metrics"]["rollout"]["horizons"]==[1,5,10,25])
    check("zero_shot_failure_is_conjunctive_reported_and_triggers_adaptation",result["zero_shot_acceptance"]["all_thresholds_required"] and result["zero_shot_acceptance"]["failure_triggers_adaptation"] and result["zero_shot_acceptance"]["failure_is_reported_not_hidden"])
    target=result["conditional_target_training"];check("adaptation_specialist_and_state_only_training_are_matched_and_bounded",target["trigger"]=="if_and_only_if_zero_shot_acceptance_is_false" and set(target["models"])=={"adapted_shared","target_from_scratch_specialist","target_state_only_specialist"} and target["maximum_total_optimizer_steps"]==1404 and target["retry_forbidden"])
    heldout=result["heldout_evaluation"];check("heldout_acceptance_and_negative_transfer_reporting_are_frozen",heldout["roles"]==["droid_heldout_task_test","droid_stress"] and heldout["heldout_task_acceptance"]["all_thresholds_required"] and heldout["negative_transfer"]["must_report"] and heldout["retuning_after_open_forbidden"])
    unsigned=dict(result);receipt=unsigned.pop("cross_embodiment_preregistration_receipt_id");check("complete_preregistration_receipt_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm661-g5-") as temporary:
        directory=Path(temporary);output=directory/"result.json";run=subprocess.run([sys.executable,str(ROOT/"compile_cross_embodiment_evaluation_preregistration.py"),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("cross_embodiment_preregistration_receipt_id")==receipt==build()["cross_embodiment_preregistration_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
        bad_policy=json.loads(POLICY.read_text(encoding="utf-8"));bad_policy["zero_shot_acceptance"]["all_thresholds_required"]=False;badp=directory/"bad-policy.json";badp.write_bytes(canonical(bad_policy));bada=directory/"bad-arch.py";bada.write_bytes(ARCH.read_bytes()+b"\n# drift\n");forbidden=directory/"bundle";forbidden.mkdir();(forbidden/"droid-heldout-task-test-target-residual.npy").write_bytes(b"forbidden")
        check("policy_architecture_or_early_target_mutation_fails_closed",refused(lambda:build(policy=badp)) and refused(lambda:build(arch=bada)) and refused(lambda:build(bundle=forbidden)))
    check("preregistration_initializes_no_persistent_model_and_opens_no_target_or_authority",not result["model_initialized"] and not result["calibration_targets_opened"] and not result["heldout_task_targets_opened"] and not result["stress_targets_opened"] and not result["metrics_computed"] and not result["inference_executed"] and not result["training_executed"] and not result["retuning_performed"] and not result["visual_processing_performed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed=sum(bool(x["passed"]) for x in checks);evidence={"schema":"worldmodel.round661.cross-embodiment-evaluation-preregistration-evidence.v1","round":661,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate4_evidence_identity":result["gate4_evidence_identity"],"cross_embodiment_preregistration_receipt_id":receipt,"policy_sha256":result["policy_sha256"],"architecture_source_sha256":result["architecture_source_sha256"],"trainable_parameters":17697,"source_optimizer_steps_maximum":1100,"conditional_target_optimizer_steps_maximum":1404,"total_optimizer_steps_maximum":2504,"conformal_order_statistic_rank":8,"rollout_horizons":[1,5,10,25],"model_initialized":False,"calibration_targets_opened":False,"heldout_task_targets_opened":False,"stress_targets_opened":False,"metrics_computed":False,"inference_executed":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-661-cross-embodiment-evaluation-preregistration-certificate.json").write_bytes(canonical(result));(ROOT/"data/round-661-cross-embodiment-evaluation-preregistration-evidence.json").write_bytes(canonical(evidence));assert len(checks)==16,len(checks);assert passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0

if __name__=="__main__":raise SystemExit(main())
