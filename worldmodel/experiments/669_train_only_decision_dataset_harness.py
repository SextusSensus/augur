from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

POLICY_EVIDENCE = ROOT / "data/round-669-train-only-decision-dataset-policy-evidence.json"
ATTEMPT1_RESULT = ROOT / "data/round-669-train-only-decision-dataset-attempt1.json"
ATTEMPT1_DATASET = ROOT / "data/round-669-train-only-decision-dataset-attempt1.npz"
RESULT = ROOT / "data/round-669-train-only-decision-dataset.json"
DATASET = ROOT / "data/round-669-train-only-decision-dataset.npz"
POLICY_EVIDENCE_ID = "f64de92dad5d672252a338a0917c90104e99840c9c543dd90b759d361c91da67"
DATASET_SHA = "341355dab3661f6c33e4d622b18be30c3b4a8c6770bd5919e9176d9b97581251"
RECEIPT = "e58fd3d1a5cb99540a67b2961807594587011f3b21d576ab142a1412bb6e75e4"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def valid(row: dict) -> bool:
    body = dict(row); identity = body.pop("evidence_identity", None)
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def main() -> int:
    policy = json.loads(POLICY_EVIDENCE.read_text()); attempt1 = json.loads(ATTEMPT1_RESULT.read_text()); result = json.loads(RESULT.read_text())
    result_body = dict(result); receipt = result_body.pop("decision_dataset_receipt_id")
    with np.load(DATASET, allow_pickle=False) as archive: arrays = {name: archive[name] for name in archive.files}
    checks = []
    def check(name: str, value: bool) -> None: checks.append({"name": name, "passed": bool(value)})
    check("policy_evidence_is_exact", policy["evidence_identity"] == POLICY_EVIDENCE_ID and valid(policy))
    check("result_is_content_addressed", receipt == RECEIPT == hashlib.sha256(canonical(result_body)).hexdigest())
    check("dataset_is_exact", sha(DATASET) == DATASET_SHA and result["artifact"]["bytes"] == DATASET.stat().st_size)
    check("failed_attempt1_is_preserved", ATTEMPT1_DATASET.is_file() and attempt1["simulator_outcome_count"] == 3072 and attempt1["pair_count"] == 0 and attempt1["quality"]["oracle_success_rate"] == 0)
    check("population_and_outcome_count_are_exact", result["scene_count"] == 192 and result["candidate_count"] == 16 and result["simulator_outcome_count"] == 3072)
    check("three_friction_regimes_are_balanced", result["friction_regime_counts"] == [64, 64, 64])
    check("five_grouped_folds_cover_all_scenes", sum(result["fold_counts"]) == 192 and len(result["fold_counts"]) == 5)
    check("history_state_candidate_and_outcome_shapes_are_exact", arrays["history"].shape == (192, 4, 28) and arrays["decision_state"].shape == (192, 13) and arrays["candidate_action_sequences"].shape == (192, 16, 80, 3) and arrays["goal_distance"].shape == (192, 16))
    check("all_arrays_are_finite", all(np.isfinite(value).all() for value in arrays.values()))
    check("every_scene_is_oracle_solvable", result["quality"]["oracle_success_rate"] == 1.0)
    check("every_scene_has_success_and_failure", result["quality"]["mixed_success_failure_scene_fraction"] == 1.0)
    check("oracle_has_substantial_advantage_over_random", result["quality"]["mean_random_goal_distance_metres"] - result["quality"]["mean_oracle_goal_distance_metres"] >= .05)
    check("ranking_pairs_are_substantial", result["pair_count"] == len(arrays["pair_scene"]) and result["pair_count"] >= 20000)
    check("all_branches_are_constraint_compliant", result["quality"]["constraint_violation_rate"] == 0.0)
    check("protected_roles_and_authority_remain_absent", not any(result[name] for name in ("protected_roles_assigned", "protected_targets_materialized", "protected_outcomes_materialized", "learned_claim_authorized", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")))
    before = {str(path): sha(path) for path in (POLICY_EVIDENCE, ATTEMPT1_RESULT, ATTEMPT1_DATASET, RESULT, DATASET)}
    with tempfile.TemporaryDirectory(prefix="wm669-g3-") as directory:
        root = Path(directory); dataset = root / DATASET.name; output = root / RESULT.name
        run = subprocess.run([sys.executable, str(ROOT / "generate_train_only_decision_dataset.py"), "--dataset", str(dataset), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=900)
        check("full_candidate_outcome_replay_is_byte_identical", run.returncode == 0 and dataset.read_bytes() == DATASET.read_bytes() and output.read_bytes() == RESULT.read_bytes() and before == {str(path): sha(path) for path in (POLICY_EVIDENCE, ATTEMPT1_RESULT, ATTEMPT1_DATASET, RESULT, DATASET)})
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round669.train-only-decision-dataset-evidence.v1","round":669,"gate":3,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"decision_dataset_receipt_id":RECEIPT,"simulator_outcome_count":3072,"pair_count":20408,"protected_roles_assigned":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT / "data/round-669-train-only-decision-dataset-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2); print(json.dumps(evidence, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
