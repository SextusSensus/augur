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

from src.external_aloha_insertion_trajectory_audit import (
    ExternalAlohaInsertionTrajectoryAuditError,
    audit_external_aloha_insertion_trajectories,
)
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-660-external-insertion-source-evidence.json"
POLICY = ROOT / "specs/round660_gate2_insertion_trajectory_audit_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-insertion-scripted-8ab660"


def build(gate1: Path = GATE1, policy: Path = POLICY, cache: Path = CACHE):
    return audit_external_aloha_insertion_trajectories(gate1, policy, cache)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalAlohaInsertionTrajectoryAuditError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    inputs = [GATE1, POLICY, *sorted((CACHE / "data/chunk-000").glob("*.parquet")), CACHE / "meta/episodes/chunk-000/file-000.parquet", CACHE / "meta/info.json", CACHE / "meta/tasks.parquet"]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate1_external_insertion_source_evidence_is_exact", result["gate1_evidence_identity"] == "fd93eee88594539391607293078cc102621a8f8367ea687ada4d6d48986a3ee0" and result["external_insertion_source_receipt_id"] == "96ad8a4760b29e043c8a325b9546045ff70e83d2e6623dcf0670b04b44bf6802")
    check("all_three_publisher_shards_and_metadata_files_are_reverified", len(result["verified_content_sha256"]) == 6 and result["data_shard_count"] == 3)
    check("exact_nonvisual_tabular_schema_is_preserved", result["tabular_columns"] == ["observation.state", "action", "episode_index", "frame_index", "timestamp", "next.done", "index", "task_index"] and not result["visual_tabular_columns_present"])
    check("all_fifty_episodes_and_twenty_thousand_frames_are_present", result["episode_count"] == 50 and result["frame_count"] == 20000 and result["frames_per_episode"] == 400)
    check("exactly_19950_within_episode_transitions_are_available", result["transition_count"] == 19950)
    check("shard_rows_boundaries_and_global_indices_are_continuous", result["shard_row_counts"] == [7200, 7200, 5600] and result["shard_episode_ranges"] == [[0, 17], [18, 35], [36, 49]] and result["global_continuity_across_shards"])
    check("all_state_and_action_vectors_are_finite_fourteen_dimensional_and_bounded", result["all_values_finite"] and result["state_dimension"] == result["action_dimension"] == 14 and all(lo <= hi for lo, hi in zip(result["state_coordinate_minima"], result["state_coordinate_maxima"])) and all(lo <= hi for lo, hi in zip(result["action_coordinate_minima"], result["action_coordinate_maxima"])))
    check("state_action_names_match_the_frozen_round659_aloha_interface", result["state_action_motor_names_equal"] and result["round659_interface_names_match"] and len(result["motor_names"]) == 14)
    check("fifty_hertz_timestamp_grid_and_episode_terminals_are_verified", result["fps"] == 50 and result["time_step_seconds"] == 0.02 and result["maximum_timestamp_error_seconds"] < 0.000001 and result["terminal_count"] == 50)
    check("episode_metadata_ranges_shards_and_insertion_task_match_rows", result["episode_metadata_ranges_match"] and result["task_count"] == 1 and result["task"] == "Insert the peg into the socket.")
    unsigned = dict(result)
    receipt = unsigned.pop("insertion_trajectory_audit_receipt_id")
    check("complete_insertion_trajectory_audit_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g2-") as temporary:
        directory = Path(temporary)
        output = directory / "result.json"
        run = subprocess.run(
            [sys.executable, str(ROOT / "audit_external_aloha_insertion_trajectories.py"), "--gate1-evidence", str(GATE1), "--policy", str(POLICY), "--cache-root", str(CACHE), "--output", str(output)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("insertion_trajectory_audit_receipt_id") == receipt == build()["insertion_trajectory_audit_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate1 = json.loads(GATE1.read_text(encoding="utf-8")); bad_gate1["frame_count"] = 19999
        bad_gate1_path = directory / "bad-gate1.json"; bad_gate1_path.write_bytes(canonical(bad_gate1))
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["expected"]["frames"] = 19999
        bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        check("stale_gate1_and_frozen_policy_mutations_fail_closed", refused(lambda: build(gate1=bad_gate1_path)) and refused(lambda: build(policy=bad_policy_path)))
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache)
        shard = bad_cache / "data/chunk-000/file-001.parquet"; shard.write_bytes(shard.read_bytes()[:-1] + b"0")
        shard_refused = refused(lambda: build(cache=bad_cache))
        shutil.rmtree(bad_cache); shutil.copytree(CACHE, bad_cache)
        metadata = bad_cache / "meta/info.json"; metadata.write_bytes(metadata.read_bytes()[:-1] + b"0")
        metadata_refused = refused(lambda: build(cache=bad_cache))
        check("post_gate1_shard_and_interface_metadata_substitution_fail_closed", shard_refused and metadata_refused)
        missing_cache = directory / "missing-cache"; shutil.copytree(CACHE, missing_cache); (missing_cache / "data/chunk-000/file-002.parquet").unlink()
        check("missing_publisher_shard_fails_closed", refused(lambda: build(cache=missing_cache)))
    check("audit_opens_no_prediction_target_and_preserves_no_authority_boundary", not result["prediction_targets_materialized"] and not result["test_targets_opened"] and result["native_coordinates_only"] and not result["object_state_available"] and not result["contact_state_available"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round660.external-insertion-trajectory-audit-evidence.v1",
        "round": 660,
        "gate": 2,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate1_evidence_identity": result["gate1_evidence_identity"],
        "insertion_trajectory_audit_receipt_id": receipt,
        "episode_count": 50,
        "frame_count": 20000,
        "transition_count": 19950,
        "data_shard_count": 3,
        "shard_row_counts": [7200, 7200, 5600],
        "frames_per_episode": 400,
        "fps": 50,
        "state_dimension": 14,
        "action_dimension": 14,
        "terminal_count": 50,
        "task": result["task"],
        "robot_type": result["robot_type"],
        "motor_names": result["motor_names"],
        "maximum_timestamp_error_seconds": result["maximum_timestamp_error_seconds"],
        "native_coordinates_only": True,
        "visual_processing_performed": False,
        "prediction_targets_materialized": False,
        "test_targets_opened": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-external-insertion-trajectory-audit-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-external-insertion-trajectory-audit-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
