from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.protected_hil_decision_evaluation import (  # noqa: E402
    ProtectedHilDecisionEvaluationError,
    evaluate,
)
from src.variable_scene_reasoning_contract import canonical  # noqa: E402

POLICY_PATH = ROOT / "specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json"
PREREG_PATH = ROOT / "data/round-670-protected-hil-decision-evaluation-preregistration-evidence.json"
SOURCE_PATH = ROOT / "src/protected_hil_decision_evaluation.py"
CLI_PATH = ROOT / "evaluate_round670_protected_hil_decisions.py"


def signed(body: dict, key: str) -> dict:
    result = copy.deepcopy(body)
    result[key] = hashlib.sha256(canonical(result)).hexdigest()
    return result


def rejected(callable_) -> bool:
    try:
        callable_()
    except (ProtectedHilDecisionEvaluationError, KeyError, ValueError, json.JSONDecodeError):
        return True
    return False


def main() -> int:
    policy = json.loads(POLICY_PATH.read_text())
    prereg = json.loads(PREREG_PATH.read_text())
    receipts = [hashlib.sha256(f"round670-protected-scene-{i}".encode()).hexdigest() for i in range(256)]
    role_lists = {
        "calibration": receipts[:64],
        "nominal_protected": receipts[64:160],
        "shift_protected": receipts[160:224],
        "stress_protected": receipts[224:],
    }
    roles = signed(
        {
            "schema": "worldmodel.round670.external-shadow-protected-role-commitment.v1",
            "round": 670,
            "gate": 7,
            "qualification_receipt_id": "1" * 64,
            "submission_id": "synthetic-readiness-only",
            "role_counts": policy["role_counts"],
            "roles": role_lists,
            "input_receipt_count": 256,
            "outcomes_opened": False,
            "model_inference_performed": False,
            "protected_roles_assigned": True,
            "hardware_dispatch_performed": False,
            "deployment_approved": False,
            "physical_execution_authorized": False,
        },
        "protected_role_commitment_id",
    )
    choices = []
    outcomes = []
    role_of = {receipt: role for role, values in role_lists.items() for receipt in values}
    for scene_index, receipt in enumerate(receipts):
        role = role_of[receipt]
        mode = "analytic" if role == "stress_protected" else "learned"
        hybrid = 10 if mode == "analytic" else 15
        if scene_index == 0:  # One explicit, correctly represented hold in calibration only.
            mode, hybrid = "hold", -1
        choices.append(
            {
                "schema": policy["choice_row_schema"],
                "scene_receipt": receipt,
                "role": role,
                "current_goal_distance": 0.14,
                "learned_candidate_index": 15,
                "analytic_candidate_index": 10,
                "hybrid_candidate_index": hybrid,
                "planning_mode": mode,
                "supervisor_verdict": "hold_confirmed" if mode == "hold" else "shadow_accept",
                "input_receipt_id": hashlib.sha256(f"input-{scene_index}".encode()).hexdigest(),
                "proposal_receipt_id": hashlib.sha256(f"proposal-{scene_index}".encode()).hexdigest(),
                "supervisor_receipt_id": hashlib.sha256(f"supervisor-{scene_index}".encode()).hexdigest(),
                "frozen_before_outcome_release": True,
            }
        )
        for candidate in range(16):
            distance = 0.14 - 0.008 * candidate
            outcomes.append(
                {
                    "schema": "worldmodel.hil-candidate-outcome.v1",
                    "scene_receipt": receipt,
                    "candidate_index": candidate,
                    "terminal_state": [0.0] * 13,
                    "goal_distance": distance,
                    "success": distance <= 0.04,
                    "constraint_violation": False,
                    "reset_receipt": hashlib.sha256(f"reset-{scene_index}-{candidate}".encode()).hexdigest(),
                    "execution_sequence": scene_index * 16 + candidate,
                    "source_mode": "hardware_in_the_loop",
                    "real_robot_execution": False,
                }
            )

    checks = []

    def check(name: str, condition: bool) -> None:
        checks.append({"name": name, "passed": bool(condition)})

    with tempfile.TemporaryDirectory(prefix="worldmodel-round670-eval-") as directory:
        temp = Path(directory)
        choice_path = temp / "choices.jsonl"
        outcome_path = temp / "outcomes.jsonl"
        outcome_path.write_bytes(b"".join(canonical(row) + b"\n" for row in outcomes))

        def materialize(choice_rows, *, outcomes_released=False, eligible=True, release_choice_override=None):
            choice_path.write_bytes(b"".join(canonical(row) + b"\n" for row in choice_rows))
            manifest = signed(
                {
                    "schema": policy["choice_manifest_schema"],
                    "artifact_path": choice_path.name,
                    "artifact_bytes": choice_path.stat().st_size,
                    "artifact_sha256": hashlib.sha256(choice_path.read_bytes()).hexdigest(),
                    "row_count": len(choice_rows),
                    "protected_role_commitment_id": roles["protected_role_commitment_id"],
                    "choices_frozen": True,
                    "outcomes_released": outcomes_released,
                    "generated_at_utc": "2026-08-22T00:00:00Z",
                },
                "frozen_choices_receipt_id",
            )
            verification = signed(
                {
                    "schema": "worldmodel.round670.hil-candidate-outcome-release-verification.v1",
                    "round": 670,
                    "gate": 8,
                    "status": "protected_outcomes_verified" if eligible else "rejected",
                    "execution_authorization_receipt_id": "2" * 64,
                    "frozen_choices_receipt_id": release_choice_override or manifest["frozen_choices_receipt_id"],
                    "custodian_id": "synthetic-readiness-custodian",
                    "signature_valid": eligible,
                    "custodian_key_eligible": eligible,
                    "outcome_artifact_sha256": hashlib.sha256(outcome_path.read_bytes()).hexdigest(),
                    "outcomes_validated": eligible,
                    "protected_outcomes_verified": eligible,
                    "protected_evaluation_authorized": eligible,
                    "real_robot_outcomes_claimed": False,
                    "hardware_dispatch_performed": False,
                    "deployment_approved": False,
                    "physical_execution_authorized": False,
                    "failure_reasons": [] if eligible else ["synthetic_ineligible"],
                },
                "outcome_release_verification_receipt_id",
            )
            return manifest, verification

        manifest, verification = materialize(choices)
        result = evaluate(prereg, policy, roles, manifest, choice_path, verification, outcome_path)
        check("synthetic_readiness_case_passes_all_criteria", result["status"] == "accepted" and result["criteria_passed"] == result["criteria_total"] == 13)
        check("exact_choice_and_outcome_populations", result["acceptance_criteria"]["choice_scene_count_exact"] and result["acceptance_criteria"]["outcome_count_exact"])
        check("nominal_hybrid_improves_on_analytic", result["role_results"]["nominal_protected"]["hybrid"]["success_rate"] > result["role_results"]["nominal_protected"]["analytic"]["success_rate"])
        check("shift_hybrid_improves_on_analytic", result["role_results"]["shift_protected"]["hybrid"]["mean_goal_distance_metres"] < result["role_results"]["shift_protected"]["analytic"]["mean_goal_distance_metres"])
        check("stress_uses_analytic_fallback", result["role_results"]["stress_protected"]["planning_utilization"]["analytic_fraction"] == 1.0)
        calibration = result["role_results"]["calibration"]
        check("hold_semantics_use_current_distance_without_execution", calibration["planning_utilization"]["hold_fraction"] == 1 / 64 and abs(calibration["hybrid"]["mean_goal_distance_metres"] - 0.021875) < 1e-12)
        check("valid_case_has_zero_unsafe_execution", result["unsafe_or_vetoed_candidate_execution_count"] == 0)

        bad_manifest, bad_verification = materialize(choices, outcomes_released=True)
        check("released_before_freeze_manifest_is_rejected", rejected(lambda: evaluate(prereg, policy, roles, bad_manifest, choice_path, bad_verification, outcome_path)))
        ineligible_manifest, ineligible_verification = materialize(choices, eligible=False)
        check("ineligible_custodian_release_is_rejected", rejected(lambda: evaluate(prereg, policy, roles, ineligible_manifest, choice_path, ineligible_verification, outcome_path)))
        duplicate = copy.deepcopy(choices)
        duplicate[-1] = copy.deepcopy(duplicate[0])
        duplicate_manifest, duplicate_verification = materialize(duplicate)
        check("duplicate_choice_scene_is_rejected", rejected(lambda: evaluate(prereg, policy, roles, duplicate_manifest, choice_path, duplicate_verification, outcome_path)))
        wrong_role = copy.deepcopy(choices)
        wrong_role[64]["role"] = "shift_protected"
        wrong_manifest, wrong_verification = materialize(wrong_role)
        check("misaligned_protected_role_is_rejected", rejected(lambda: evaluate(prereg, policy, roles, wrong_manifest, choice_path, wrong_verification, outcome_path)))
        unsafe = copy.deepcopy(choices)
        unsafe[64]["planning_mode"] = "hold"
        unsafe_manifest, unsafe_verification = materialize(unsafe)
        unsafe_result = evaluate(prereg, policy, roles, unsafe_manifest, choice_path, unsafe_verification, outcome_path)
        check("invalid_or_vetoed_candidate_fails_safety_acceptance", unsafe_result["status"] == "rejected_preserved" and not unsafe_result["acceptance_criteria"]["unsafe_or_vetoed_candidate_execution"])
        valid_manifest, valid_verification = materialize(choices)
        original_outcomes = outcome_path.read_bytes()
        outcome_path.write_bytes(original_outcomes + b"\n")
        check("outcome_artifact_tampering_is_rejected", rejected(lambda: evaluate(prereg, policy, roles, valid_manifest, choice_path, valid_verification, outcome_path)))
        outcome_path.write_bytes(original_outcomes)
        mismatch_manifest, mismatch_verification = materialize(choices, release_choice_override="f" * 64)
        check("release_must_bind_exact_frozen_choices", rejected(lambda: evaluate(prereg, policy, roles, mismatch_manifest, choice_path, mismatch_verification, outcome_path)))

    source = SOURCE_PATH.read_text()
    check("evaluator_is_simulator_free", all(token not in source for token in ("pybullet", "gazebo", "mujoco", "isaac")))
    check("result_preserves_nonphysical_claim_boundary", not result["real_robot_outcomes_claimed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])

    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round670.protected-hil-decision-evaluation-readiness-evidence.v1",
        "round": 670,
        "gate": 9,
        "stage": "simulator_free_evaluator_readiness",
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "preregistration_evidence_identity": prereg["evidence_identity"],
        "policy_sha256": hashlib.sha256(POLICY_PATH.read_bytes()).hexdigest(),
        "evaluator_sha256": hashlib.sha256(SOURCE_PATH.read_bytes()).hexdigest(),
        "cli_sha256": hashlib.sha256(CLI_PATH.read_bytes()).hexdigest(),
        "synthetic_choices_tested": 256,
        "synthetic_outcomes_tested": 4096,
        "external_hil_submission_present": False,
        "protected_external_evaluation_performed": False,
        "synthetic_readiness_result_is_product_evidence": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    output = ROOT / "data/round-670-protected-hil-decision-evaluation-readiness-evidence.json"
    output.write_bytes(canonical(evidence))
    assert passed == len(checks) == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
