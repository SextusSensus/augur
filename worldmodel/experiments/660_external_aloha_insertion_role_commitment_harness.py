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

from src.external_aloha_insertion_role_commitment import ExternalAlohaInsertionRoleCommitmentError, materialize_external_aloha_insertion_roles
from src.variable_scene_reasoning_contract import canonical

GATE2 = ROOT / "data/round-660-external-insertion-trajectory-audit-evidence.json"
POLICY = ROOT / "specs/round660_gate3_cross_task_role_commitment_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-insertion-scripted-8ab660"


def build(gate2: Path = GATE2, policy: Path = POLICY, cache: Path = CACHE):
    return materialize_external_aloha_insertion_roles(gate2, policy, cache)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalAlohaInsertionRoleCommitmentError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    sources = sorted((CACHE / "data/chunk-000").glob("*.parquet"))
    inputs = [GATE2, POLICY, *sources]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    roles = result["role_certificates"]
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate2_audit_evidence_and_receipt_are_exact", result["gate2_evidence_identity"] == "f9bba06338a946a3847b3330c87e184368f6b5ddb116f54def3d7815fc454531" and result["insertion_trajectory_audit_receipt_id"] == "71d518784c87e9ef6d785499bca03cd8b9f0da212720210c0c92eba2d048d787")
    check("sha256_rank_algorithm_message_and_dataset_revision_are_bound", result["assignment_algorithm"] == "sha256-rank-v1" and result["assignment_message"] == "{dataset_revision}:round660:episode:{episode_index}" and result["dataset_revision"] == "8ab660912970111cbb26738b11458e6fc4a4aed1")
    check("role_counts_are_exactly_10_20_12_8", result["independent_calibration_episode_count"] == 10 and result["zero_shot_test_episode_count"] == 20 and result["adaptation_train_episode_count"] == 12 and result["adapted_test_episode_count"] == 8)
    role_sets = [set(roles[name]["episode_ids"]) for name in result["role_order"]]
    check("all_fifty_episodes_are_pairwise_disjoint_and_complete", result["all_roles_episode_disjoint"] and all(not role_sets[i] & role_sets[j] for i in range(4) for j in range(i + 1, 4)) and set().union(*role_sets) == set(range(50)))
    check("independent_calibration_episode_ids_are_fixed_before_inference", roles["independent_calibration"]["episode_ids"] == [2, 9, 12, 21, 34, 35, 39, 40, 45, 48])
    check("zero_shot_test_episode_ids_are_fixed_before_inference", roles["zero_shot_test"]["episode_ids"] == [5, 8, 10, 11, 13, 14, 16, 17, 18, 19, 22, 23, 24, 25, 26, 31, 32, 38, 42, 49])
    check("adaptation_and_adapted_test_episode_ids_are_fixed", roles["adaptation_train"]["episode_ids"] == [0, 1, 3, 6, 7, 15, 20, 27, 30, 36, 37, 46] and roles["adapted_test"]["episode_ids"] == [4, 28, 29, 33, 41, 43, 44, 47])
    check("role_transition_counts_are_exact_and_complete", result["independent_calibration_transition_count"] == 3990 and result["zero_shot_test_transition_count"] == 7980 and result["adaptation_train_transition_count"] == 4788 and result["adapted_test_transition_count"] == 3192 and result["all_transition_count"] == 19950)
    check("all_four_assignment_receipts_are_content_addressed", all(row["assignment_sha256"] == hashlib.sha256(canonical({"role": role, "episode_ids": row["episode_ids"]})).hexdigest() for role, row in roles.items()))
    expected_targets = {"independent_calibration": "376fbc434733cc56cb0324d0de4167ae33d60133143516237cfdf367fbf69c85", "zero_shot_test": "6fb0dfe16f67bb56446b2df179966a06e4827cae1c043676fe60ebf5a5659b50", "adaptation_train": "0fe491ac7f65b092c47bbd145224dffc3c261fd994bd1ff13d14e012bbacc0c5", "adapted_test": "eff49f0fae316d0e3dfcc083496ba4cef3cc58053251e8612a93035bac381064"}
    check("each_role_target_commitment_is_distinct_and_frozen", all(roles[name]["target_commitment_sha256"] == digest for name, digest in expected_targets.items()) and len(set(expected_targets.values())) == 4)
    check("target_values_and_metrics_remain_unreleased", result["targets_accessed_only_to_compute_commitments"] and not result["target_values_emitted"] and not result["metrics_computed"] and all(not row["target_values_emitted"] for row in roles.values()))
    unsigned = dict(result); receipt = unsigned.pop("cross_task_role_commitment_receipt_id")
    check("complete_role_commitment_certificate_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g3-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "materialize_external_aloha_insertion_roles.py"), "--gate2-evidence", str(GATE2), "--policy", str(POLICY), "--cache-root", str(CACHE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("cross_task_role_commitment_receipt_id") == receipt == build()["cross_task_role_commitment_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate2 = json.loads(GATE2.read_text(encoding="utf-8")); bad_gate2["transition_count"] = 0
        bad_gate2_path = directory / "bad-gate2.json"; bad_gate2_path.write_bytes(canonical(bad_gate2))
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["assignment"]["role_counts"]["zero_shot_test"] = 0
        bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        check("stale_predecessor_and_frozen_role_policy_mutations_fail_closed", refused(lambda: build(gate2=bad_gate2_path)) and refused(lambda: build(policy=bad_policy_path)))
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache)
        path = bad_cache / "data/chunk-000/file-002.parquet"; path.write_bytes(path.read_bytes()[:-1] + b"0")
        check("post_audit_publisher_shard_substitution_fails_closed", refused(lambda: build(cache=bad_cache)))
    check("commitment_executes_no_inference_training_dispatch_or_authority", not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"] and result["public_data_blinding_is_procedural_not_secret"] and not result["independent_evaluator_custody_claimed"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round660.external-insertion-role-commitment-evidence.v1",
        "round": 660,
        "gate": 3,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate2_evidence_identity": result["gate2_evidence_identity"],
        "cross_task_role_commitment_receipt_id": receipt,
        "role_certificates": roles,
        "all_episode_count": 50,
        "all_transition_count": 19950,
        "all_roles_episode_disjoint": True,
        "targets_accessed_only_to_compute_commitments": True,
        "target_values_emitted": False,
        "metrics_computed": False,
        "inference_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-external-insertion-role-commitment-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-external-insertion-role-commitment-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
