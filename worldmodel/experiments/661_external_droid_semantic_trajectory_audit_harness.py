from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_droid_semantic_trajectory_audit import (
    ExternalDroidSemanticTrajectoryAuditError,
    audit_external_droid_semantic_trajectories,
)
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-661-external-droid-source-evidence.json"
POLICY = ROOT / "specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-droid-100-87301a2"


def build(gate1: Path = GATE1, policy: Path = POLICY, cache: Path = CACHE):
    return audit_external_droid_semantic_trajectories(gate1, policy, cache)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalDroidSemanticTrajectoryAuditError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    inputs = [GATE1, POLICY, *(CACHE.rglob("*"))]
    inputs = [path for path in inputs if path.is_file()]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate1_external_droid_source_evidence_is_exact", result["gate1_evidence_identity"] == "7226324fb472250bfd50baa9a14c5beaad2b8df89d989ca6c6a71e41695bfb68")
    provenance = result["historical_conversion_provenance"]
    check("historical_conversion_sources_and_original_dataset_artifact_are_bound", provenance["head_commit"] == "9f751093bc21d868b9b51fd1efe10c5122b0e54e" and len(provenance["source_files"]) == 4 and provenance["original_dataset_commit"] == "be34577ac6b71cf193a0e80a6be452c869ccc3d3" and provenance["original_parquet_sha256"] == "af218c868642b3e8a1ac06bb86d0b21b296db76eeb9486a778b7f4400a84a0d2")
    semantics = result["semantic_contract"]
    check("state_is_cartesian_pose_euler_plus_observed_gripper", [entry["quantity"] for entry in semantics["state"]] == ["end_effector_cartesian_position", "end_effector_euler_orientation", "observed_gripper_position"])
    check("action_is_cartesian_velocity_plus_inverted_commanded_gripper", [entry["quantity"] for entry in semantics["action"]] == ["commanded_cartesian_linear_velocity", "commanded_cartesian_angular_velocity", "one_minus_commanded_source_gripper_position"])
    check("unresolved_scale_and_euler_order_are_not_overclaimed", not semantics["physical_velocity_scale_resolved"] and not semantics["euler_convention_order_resolved"] and not semantics["joint_state_or_action"])
    check("all_structured_rows_episodes_transitions_and_tasks_are_covered", result["frame_count"] == 32212 and result["episode_count"] == 100 and result["transition_count"] == 32112 and result["task_count"] == 47)
    check("seven_dimensional_state_and_action_are_finite", result["state_dimension"] == result["action_dimension"] == 7 and result["all_values_finite"])
    check("episode_ranges_indices_tasks_and_terminals_are_consistent", result["episode_metadata_ranges_match"] and result["episode_tasks_match_registry"] and result["terminal_count"] == 100)
    check("fifteen_hertz_timestamp_grid_is_verified", result["fps"] == 15 and result["maximum_timestamp_error_seconds"] <= 0.000004)
    check("wrapped_euler_topology_prevents_false_two_pi_jumps", result["wrapped_angle_deltas_required"] and result["maximum_raw_euler_step_radians"] > 6.28 and result["maximum_wrapped_euler_step_radians"] < 0.4)
    check("state_and_action_gripper_coordinates_remain_in_unit_interval", 0 <= result["state_coordinate_minima"][6] <= result["state_coordinate_maxima"][6] <= 1 and 0 <= result["action_coordinate_minima"][6] <= result["action_coordinate_maxima"][6] <= 1)
    unsigned = dict(result); receipt = unsigned.pop("droid_semantic_trajectory_audit_receipt_id")
    check("complete_semantic_trajectory_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm661-g2-") as temporary:
        directory = Path(temporary)
        output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "audit_external_droid_semantic_trajectories.py"), "--gate1-evidence", str(GATE1), "--policy", str(POLICY), "--cache-root", str(CACHE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("droid_semantic_trajectory_audit_receipt_id") == receipt == build()["droid_semantic_trajectory_audit_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["semantic_contract"]["joint_state_or_action"] = True
        bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        bad_gate1 = json.loads(GATE1.read_text(encoding="utf-8")); bad_gate1["publisher_frame_count"] = 1
        bad_gate1_path = directory / "bad-gate1.json"; bad_gate1_path.write_bytes(canonical(bad_gate1))
        check("semantic_relabeling_and_gate1_mutation_fail_closed", refused(lambda: build(policy=bad_policy_path)) and refused(lambda: build(gate1=bad_gate1_path)))
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache)
        shard = bad_cache / "data/chunk-000/file-000.parquet"; shard.write_bytes(shard.read_bytes()[:-1] + b"0")
        check("publisher_trajectory_substitution_fails_closed", refused(lambda: build(cache=bad_cache)))
    check("qualification_opens_no_split_target_training_or_authority", result["semantic_qualification_completed"] and result["semantic_training_eligible"] and not result["visual_processing_performed"] and not result["prediction_targets_materialized"] and not result["split_materialized"] and not result["test_targets_opened"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema":"worldmodel.round661.external-droid-semantic-trajectory-audit-evidence.v1",
        "round":661,"gate":2,"status":"pass" if passed == 16 else "fail",
        "checks":checks,"checks_passed":passed,"checks_total":16,
        "gate1_evidence_identity":result["gate1_evidence_identity"],
        "droid_semantic_trajectory_audit_receipt_id":receipt,
        "historical_conversion_commit":provenance["head_commit"],
        "episode_count":100,"frame_count":32212,"transition_count":32112,"task_count":47,"fps":15,
        "state_dimension":7,"action_dimension":7,
        "maximum_timestamp_error_seconds":result["maximum_timestamp_error_seconds"],
        "maximum_raw_euler_step_radians":result["maximum_raw_euler_step_radians"],
        "maximum_wrapped_euler_step_radians":result["maximum_wrapped_euler_step_radians"],
        "semantic_qualification_completed":True,"semantic_training_eligible":True,
        "visual_processing_performed":False,"prediction_targets_materialized":False,"split_materialized":False,
        "test_targets_opened":False,"inference_executed":False,"training_executed":False,
        "hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-droid-semantic-trajectory-audit-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-661-droid-semantic-trajectory-audit-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
