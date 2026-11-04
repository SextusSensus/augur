from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


GATE3 = ROOT / "data/round-666-fresh-panda-campaign-role-assembly-evidence.json"
ROLES = ROOT / "data/round-666-fresh-panda-campaign-role-manifest.json"
POLICY = ROOT / "specs/round666_gate4_training_calibration_execution_policy.json"
PREREG = ROOT / "data/round-665-panda-push-hybrid-preregistration.json"
PRIOR = ROOT / "data/round-665-panda-push-analytic-prior.json"
TRAIN = ROOT / "data/round665-panda-push-typed/train_transitions.npz"
SOURCE = ROOT / "src/fresh_panda_training_calibration.py"

GATE3_ID = "8262d43e2e8c52ba750909459467ed3dc834646fd9a8f66f57909b69785959a6"
POLICY_SHA = "1ddc77f310fc38b64af800a71715247472b3e88f0d6d218b9bdf6305db7eef33"
SOURCE_SHA = "50068475ac9c2ebf94f7abbfb27fd8723c1d6266559a6e30a07be88f2d51543c"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    inputs = (GATE3, ROLES, POLICY, PREREG, PRIOR, TRAIN, SOURCE)
    before = {str(path): sha256(path) for path in inputs}
    gate3 = json.loads(GATE3.read_text(encoding="utf-8"))
    roles = json.loads(ROLES.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate3_role_evidence_is_exact", gate3["evidence_identity"] == policy["gate3_evidence_identity"] == GATE3_ID)
    check("execution_policy_is_frozen_and_exact", sha256(POLICY) == POLICY_SHA and policy["status"] == "frozen-before-training-or-calibration-target-access")
    check("fresh_campaign_receipt_is_bound", roles["fresh_campaign_role_receipt_id"] == policy["fresh_campaign_role_receipt_id"])
    check("retained_preregistration_is_exact", sha256(PREREG) == policy["retained_preregistration_sha256"])
    check("retained_analytic_prior_is_exact", sha256(PRIOR) == policy["retained_analytic_prior_sha256"])
    check("train_artifact_is_exact", sha256(TRAIN) == policy["train_artifact_sha256"])
    check("corrected_training_source_is_exact", sha256(SOURCE) == policy["corrected_training_source_sha256"] == SOURCE_SHA)
    check("three_frozen_model_families_are_preserved", policy["models"] == ["hybrid_residual", "learned_only", "state_only"] and set(prereg["models"]) == set(policy["models"]))
    check("fixed_optimizer_budget_is_1000_each_3000_total", policy["steps_per_model"] == prereg["training"]["steps_per_model"] == 1000 and policy["total_optimizer_steps"] == prereg["training"]["total_optimizer_steps"] == 3000)
    source_text = SOURCE.read_text(encoding="utf-8")
    ast.parse(source_text)
    check("runtime_optimizer_counter_is_executable", "optimizer.step()\n        optimizer_steps_completed += 1" in source_text and "optimizer_steps_completed != steps" in source_text)
    check("aggregate_runtime_counter_is_asserted", "actual_steps = sum" in source_text and "actual_steps != settings[\"total_optimizer_steps\"]" in source_text)
    check("all_checkpoint_hashes_precede_calibration_access", "checkpoint_hashes_finalized_before_calibration" in source_text and source_text.index("checkpoint_hashes_finalized_before_calibration =") < source_text.index("with np.load(retained_dataset_path"))
    check("fresh_calibration_commitment_is_bound", roles["target_commitments"]["calibration"] == policy["calibration_target_commitment"])
    check("heldout_and_stress_commitments_are_bound", roles["target_commitments"]["heldout"] == policy["heldout_target_commitment"] and roles["target_commitments"]["stress"] == policy["stress_target_commitment"])
    check("no_retry_selection_or_adaptive_tuning_is_allowed", policy["retry_count"] == 0 and not policy["checkpoint_selection_performed"] and prereg["training"]["retry_count"] == 0 and not prereg["training"]["validation_selection"])
    boundary = policy["claim_boundary"]
    check("targets_training_hardware_and_deployment_remain_closed", before == {str(path): sha256(path) for path in inputs} and all(not value for value in boundary.values()) and not roles["calibration_targets_opened"] and not roles["heldout_targets_opened"] and not roles["stress_targets_opened"] and not roles["training_executed"])

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round666.training-calibration-execution-preregistration-evidence.v1",
        "round": 666,
        "gate": 4,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate3_evidence_identity": GATE3_ID,
        "policy_sha256": POLICY_SHA,
        "corrected_training_source_sha256": SOURCE_SHA,
        "total_optimizer_steps": 3000,
        "calibration_targets_opened": False,
        "heldout_targets_opened": False,
        "stress_targets_opened": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-666-training-calibration-execution-preregistration-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
