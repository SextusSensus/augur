from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_droid_task_role_commitment import (
    ExternalDroidTaskRoleCommitmentError,
    commit_external_droid_task_roles,
)
from src.variable_scene_reasoning_contract import canonical

GATE2 = ROOT / "data/round-661-droid-semantic-trajectory-audit-evidence.json"
GATE1 = ROOT / "data/round-661-external-droid-source-evidence.json"
GATE2_POLICY = ROOT / "specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"
POLICY = ROOT / "specs/round661_gate3_droid_task_role_commitment_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-droid-100-87301a2"


def build(gate2: Path = GATE2, policy: Path = POLICY):
    return commit_external_droid_task_roles(gate2, GATE1, GATE2_POLICY, policy, CACHE)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalDroidTaskRoleCommitmentError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    inputs = [GATE2, GATE1, GATE2_POLICY, POLICY, *(path for path in CACHE.rglob("*") if path.is_file())]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    roles = result["roles"]
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate2_semantic_qualification_is_exact_and_replayed", result["gate2_evidence_identity"] == "cf5be1b260ba439430b698a334d90739adf2500c5608b6ef2ee80c6cbceda24f" and result["droid_semantic_trajectory_audit_receipt_id"] == "a798998f91d5ccfab6311366f5dabca17265e5581bd9170a4db96485651b6916")
    check("assignment_is_task_hash_ranked_under_frozen_salt", result["assignment"]["unit"] == "exact_task_string" and result["assignment"]["ranking"] == "ascending_sha256_then_utf8_task" and result["assignment"]["salt"] == "worldmodel-round661-task-role-v1:")
    check("target_train_role_has_frozen_cardinality", (roles["target_train"]["task_count"], roles["target_train"]["episode_count"], roles["target_train"]["frame_count"], roles["target_train"]["transition_count"]) == (27, 27, 9858, 9831))
    check("calibration_role_has_frozen_cardinality", (roles["calibration"]["task_count"], roles["calibration"]["episode_count"], roles["calibration"]["frame_count"], roles["calibration"]["transition_count"]) == (8, 8, 2834, 2826))
    check("heldout_task_test_role_has_frozen_cardinality", (roles["heldout_task_test"]["task_count"], roles["heldout_task_test"]["episode_count"], roles["heldout_task_test"]["frame_count"], roles["heldout_task_test"]["transition_count"]) == (8, 8, 2517, 2509))
    check("stress_role_has_frozen_cardinality", (roles["stress"]["task_count"], roles["stress"]["episode_count"], roles["stress"]["frame_count"], roles["stress"]["transition_count"]) == (4, 57, 17003, 16946))
    check("all_tasks_episodes_frames_and_transitions_are_covered", result["task_count"] == 47 and result["episode_count"] == 100 and result["frame_count"] == 32212 and result["transition_count"] == 32112 and result["complete_coverage"])
    task_sets = [set(role["task_indices"]) for role in roles.values()]
    episode_sets = [set(role["episode_indices"]) for role in roles.values()]
    check("task_groups_are_pairwise_disjoint", result["task_groups_pairwise_disjoint"] and all(not left & right for i, left in enumerate(task_sets) for right in task_sets[i + 1 :]))
    check("episode_groups_are_pairwise_disjoint", result["episode_groups_pairwise_disjoint"] and all(not left & right for i, left in enumerate(episode_sets) for right in episode_sets[i + 1 :]))
    check("empty_instruction_cohort_is_confined_to_stress", result["empty_instruction_task_role"] == "stress" and "" in roles["stress"]["tasks"] and all("" not in roles[name]["tasks"] for name in ("target_train", "calibration", "heldout_task_test")))
    commitments = [(role["input_commitment_sha256"], role["target_commitment_sha256"]) for role in roles.values()]
    check("role_inputs_and_targets_have_separate_unique_commitments", result["inputs_and_targets_committed_separately"] and all(len(a) == len(b) == 64 and a != b for a, b in commitments) and len({value for pair in commitments for value in pair}) == 8)
    check("no_role_tensor_or_target_artifact_is_materialized", all(not role["input_artifact_materialized"] and not role["target_artifact_materialized"] for role in roles.values()) and not result["prediction_targets_materialized"])
    unsigned = dict(result); receipt = unsigned.pop("droid_task_role_commitment_receipt_id")
    check("complete_role_commitment_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm661-g3-") as temporary:
        directory = Path(temporary)
        output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "commit_external_droid_task_roles.py"), "--gate2-evidence", str(GATE2), "--gate1-evidence", str(GATE1), "--gate2-policy", str(GATE2_POLICY), "--policy", str(POLICY), "--cache-root", str(CACHE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("droid_task_role_commitment_receipt_id") == receipt == build()["droid_task_role_commitment_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["assignment"]["ordered_role_task_counts"]["heldout_task_test"] = 7
        bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        bad_gate2 = json.loads(GATE2.read_text(encoding="utf-8")); bad_gate2["semantic_training_eligible"] = False
        bad_gate2_path = directory / "bad-gate2.json"; bad_gate2_path.write_bytes(canonical(bad_gate2))
        check("role_reallocation_and_stale_semantic_evidence_fail_closed", refused(lambda: build(policy=bad_policy_path)) and refused(lambda: build(gate2=bad_gate2_path)))
    check("commitment_performs_no_visual_inference_training_test_opening_or_authority", result["split_materialized"] and result["test_open_count"] == 0 and not result["test_targets_opened"] and not result["visual_processing_performed"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema":"worldmodel.round661.external-droid-task-role-commitment-evidence.v1",
        "round":661,"gate":3,"status":"pass" if passed == 16 else "fail",
        "checks":checks,"checks_passed":passed,"checks_total":16,
        "gate2_evidence_identity":result["gate2_evidence_identity"],
        "droid_task_role_commitment_receipt_id":receipt,
        "role_cardinalities":{name:{key:value for key,value in role.items() if key in ("task_count","episode_count","frame_count","transition_count")} for name,role in roles.items()},
        "input_commitments":{name:role["input_commitment_sha256"] for name,role in roles.items()},
        "target_commitments":{name:role["target_commitment_sha256"] for name,role in roles.items()},
        "task_groups_pairwise_disjoint":True,"episode_groups_pairwise_disjoint":True,"complete_coverage":True,
        "empty_instruction_task_role":"stress","split_materialized":True,"prediction_targets_materialized":False,
        "test_targets_opened":False,"test_open_count":0,"visual_processing_performed":False,
        "inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,
        "deployment_approved":False,"physical_execution_authorized":False
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-droid-task-role-commitment.json").write_bytes(canonical(result))
    (ROOT / "data/round-661-droid-task-role-commitment-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
