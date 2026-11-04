from __future__ import annotations
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.external_xarm_semantic_trajectory_audit import ExternalXarmSemanticTrajectoryAuditError, audit_external_xarm_semantic_trajectories
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-663-external-xarm-source-evidence.json"
POLICY = ROOT / "specs/round663_gate2_xarm_semantic_trajectory_audit_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23"
POLICY_SHA = "23a470e135182fed0421565a332330916024d078fd699a69780e912e6526cbee"
GATE1_ID = "1518653f21af0b276f9e6a8c33fa11dfe4670225897d80be1a06ed2ace13609d"

def build(gate1=GATE1, policy=POLICY, cache=CACHE): return audit_external_xarm_semantic_trajectories(gate1, policy, cache)
def refused(function):
    try: function(); return False
    except (ExternalXarmSemanticTrajectoryAuditError, ValueError, OSError, KeyError): return True

def main() -> int:
    inputs = (GATE1, POLICY) + tuple(sorted(path for path in CACHE.rglob("*") if path.is_file()))
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}; result = build(); checks = []
    def check(name, value): checks.append({"name": name, "passed": bool(value)})
    check("gate1_evidence_is_exact_and_self_verified", result["gate1_evidence_identity"] == GATE1_ID)
    check("frozen_semantic_audit_policy_is_exact", hashlib.sha256(POLICY.read_bytes()).hexdigest() == POLICY_SHA)
    provenance = result["conversion_provenance"]
    check("tfds_and_historical_lerobot_conversion_lineage_is_bound", provenance["lerobot_commit"] == "9f751093bc21d868b9b51fd1efe10c5122b0e54e" and len([key for key in provenance if key.endswith("_source")]) == 4)
    check("all_rows_episodes_and_transitions_are_audited", result["frame_count"] == 7490 and result["episode_count"] == 102 and result["transition_count"] == 7388)
    check("episode_frame_global_time_and_terminal_continuity_pass", result["episode_metadata_ranges_match"] and result["terminal_count"] == 102 and result["maximum_timestamp_error_seconds"] <= 0.000001)
    check("single_task_registry_and_episode_metadata_agree", result["task_count"] == 1 and result["episode_tasks_match_registry"])
    check("finite_eight_state_seven_action_interface_passes", result["all_values_finite"] and result["state_dimension"] == 8 and result["action_dimension"] == 7)
    check("six_measured_state_channels_and_two_masked_padding_channels_are_exact", result["available_state_dimension"] == 6 and result["state_availability_mask"] == [True, True, True, True, True, True, False, False] and result["padding_columns_exactly_zero"])
    check("continuous_unit_interval_gripper_command_is_retained", result["gripper_unique_value_count"] == 154 and result["action_coordinate_minima"][-1] == 0 and result["action_coordinate_maxima"][-1] == 1)
    check("absolute_pose_and_principal_angle_semantics_are_recorded", result["semantic_contract"]["action_type"] == "absolute_pose_target" and result["semantic_contract"]["rotation_unit"].startswith("radian"))
    metrics = result["command_response_delay_metrics"]
    check("all_seven_preregistered_command_delays_are_evaluated", set(metrics) == {str(index) for index in range(7)} and metrics["0"]["sample_count"] == 7490 and metrics["6"]["sample_count"] == 6878)
    check("unique_three_step_response_signature_passes", result["best_command_response_delay_steps"] == 3 and result["best_command_response_delay_seconds"] == 0.3 and metrics["3"]["pose_rmse"] <= 0.015 and result["best_delay_improvement_over_zero"] >= 0.7)
    unsigned = dict(result); receipt = unsigned.pop("xarm_semantic_trajectory_audit_receipt_id")
    check("complete_audit_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm663-g2-") as temporary:
        root = Path(temporary); output = root / "output.json"
        run = subprocess.run([sys.executable, str(ROOT / "audit_external_xarm_semantic_trajectories.py"), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and json.loads(output.read_text()) == result == build() and before == {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_policy = root / "policy.json"; bad_policy.write_bytes(POLICY.read_bytes()[:-1] + b" ")
        bad_cache = root / "cache"; shutil.copytree(CACHE, bad_cache); path = bad_cache / "data/chunk-000/file-000.parquet"; path.write_bytes(path.read_bytes()[:-1] + b"0")
        check("publisher_policy_and_gate1_mutations_fail_closed", refused(lambda: build(policy=bad_policy)) and refused(lambda: build(cache=bad_cache)) and refused(lambda: build(gate1=root / "missing.json")))
    check("audit_performs_no_split_target_opening_training_or_authority", result["semantic_qualification_completed"] and result["semantic_training_eligible"] and result["round_continuation_authorized"] and not result["prediction_targets_materialized"] and not result["split_materialized"] and not result["test_targets_opened"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema": "worldmodel.round663.xarm-semantic-trajectory-audit-evidence.v1", "round": 663, "gate": 2, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate1_evidence_identity": result["gate1_evidence_identity"], "xarm_semantic_trajectory_audit_receipt_id": receipt, "audit_verdict": result["status"], "frame_count": result["frame_count"], "transition_count": result["transition_count"], "state_availability_mask": result["state_availability_mask"], "best_command_response_delay_steps": result["best_command_response_delay_steps"], "best_command_response_delay_seconds": result["best_command_response_delay_seconds"], "best_pose_rmse": metrics["3"]["pose_rmse"], "semantic_qualification_completed": result["semantic_qualification_completed"], "semantic_training_eligible": result["semantic_training_eligible"], "round_continuation_authorized": result["round_continuation_authorized"], "training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-663-xarm-semantic-trajectory-audit-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2)); return 0
if __name__ == "__main__": raise SystemExit(main())
