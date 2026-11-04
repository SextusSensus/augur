from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from src.multitask_within_domain_evaluation import (
    MultitaskWithinDomainEvaluationError,
    execute,
)
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
RESULT = ROOT / "data/round-671-within-domain-protected-evaluation.json"
EVIDENCE = ROOT / "data/round-671-within-domain-protected-evaluation-evidence.json"
POLICY = ROOT / "specs/round671_gate8_within_domain_protected_evaluation_policy.json"
CALIBRATION_EVIDENCE = ROOT / "data/round-671-development-calibration-evidence.json"
BUNDLE = ROOT / "data/round671-development-tensors"
MODELS = ROOT / "data/round671-multitask-models"
PRIOR = ROOT / "data/round-668-panda-push-analytic-prior.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt_valid(value: dict, key: str) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def main() -> int:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    original_result_hash = sha256(RESULT)
    checks: list[dict[str, object]] = []

    def check(name: str, condition: bool) -> None:
        checks.append({"name": name, "passed": bool(condition)})

    check(
        "evaluation_certificate_is_content_addressed",
        receipt_valid(result, "within_domain_evaluation_receipt_id"),
    )
    check(
        "one_precommitted_role_opens_exactly_once",
        result.get("role") == policy["role"]
        and result.get("role_open_count") == policy["open_count"],
    )
    check(
        "all_64_episodes_and_8773_examples_are_accounted",
        result.get("episode_count") == policy["episode_count"]
        and result.get("example_count") == policy["example_count"],
    )
    expected_tasks = {source["task_id"]: source for source in policy["sources"]}
    actual_tasks = result.get("tasks", {})
    check(
        "task_populations_and_single_target_opens_are_exact",
        set(actual_tasks) == set(expected_tasks)
        and all(
            actual_tasks[task].get("episode_count") == source["episode_count"]
            and actual_tasks[task].get("example_count") == source["example_count"]
            and actual_tasks[task].get("target_open_count") == 1
            for task, source in expected_tasks.items()
        ),
    )
    expected_models = {
        "shared_ensemble",
        "shared_state_only",
        "task_specialist",
        "persistence",
        "action_permuted_primary",
        "calibrated_hybrid",
    }
    check(
        "all_precommitted_models_and_rollout_horizons_are_evaluated",
        all(
            expected_models.issubset(task["metrics"])
            and set(task["rollouts"])
            == {str(h) for h in expected_tasks[name]["rollout_horizons"]}
            and all(
                set(horizon)
                == {
                    "shared_ensemble",
                    "shared_state_only",
                    "task_specialist",
                    "persistence",
                }
                for horizon in task["rollouts"].values()
            )
            for name, task in actual_tasks.items()
        ),
    )
    numeric_values: list[float] = []
    for task in actual_tasks.values():
        for metric in task["metrics"].values():
            numeric_values.extend([metric["normalized_rmse"], metric["normalized_mae"]])
        for horizon in task["rollouts"].values():
            for metric in horizon.values():
                numeric_values.extend([metric["normalized_rmse"], metric["normalized_mae"]])
        numeric_values.extend(
            [task["conformal_coverage"], task["calibrated_eligible_fraction"]]
        )
    check(
        "all_metrics_are_finite_and_nonnegative",
        all(isinstance(x, (int, float)) and math.isfinite(x) and x >= 0 for x in numeric_values),
    )
    fraction = policy["acceptance"]["shared_rmse_fraction_of_persistence_max"]
    increase = policy["acceptance"]["action_permutation_rmse_increase_min"]
    coverage_min = policy["acceptance"]["conformal_episode_coverage_min"]
    criteria_exact = True
    for name, task in actual_tasks.items():
        metrics = task["metrics"]
        expected = {
            "beats_persistence": metrics["shared_ensemble"]["normalized_rmse"]
            <= fraction * metrics["persistence"]["normalized_rmse"],
            "action_permutation_increases_error": metrics["action_permuted_primary"][
                "normalized_rmse"
            ]
            >= (1 + increase) * metrics["shared_ensemble"]["normalized_rmse"],
            "conformal_coverage": task["conformal_coverage"] >= coverage_min,
        }
        if name == "panda-contact-push":
            expected["beats_analytic"] = metrics["shared_ensemble"][
                "normalized_rmse"
            ] <= policy["acceptance"]["panda_shared_rmse_fraction_of_analytic_max"] * metrics[
                "analytic_prior"
            ]["normalized_rmse"]
        criteria_exact &= task["criteria"] == expected
        criteria_exact &= task["accepted"] == all(expected.values())
    check("frozen_acceptance_criteria_recompute_exactly", criteria_exact)
    check(
        "shared_model_beats_persistence_on_every_task",
        all(task["criteria"]["beats_persistence"] for task in actual_tasks.values()),
    )
    check(
        "action_permutation_worsens_every_task",
        all(
            task["criteria"]["action_permutation_increases_error"]
            for task in actual_tasks.values()
        ),
    )
    check(
        "coverage_failure_is_preserved_without_claim_inflation",
        not actual_tasks["aloha-transfer-cube"]["criteria"]["conformal_coverage"]
        and not actual_tasks["panda-contact-push"]["criteria"]["conformal_coverage"]
        and actual_tasks["droid-instruction-conditioned"]["criteria"]["conformal_coverage"]
        and result.get("accepted") is False
        and result.get("status") == "rejected_preserved",
    )
    check(
        "conjunctive_overall_verdict_is_exact",
        result.get("accepted") == all(task["accepted"] for task in actual_tasks.values()),
    )
    check(
        "episode_scores_are_committed_not_emitted",
        all(
            isinstance(task.get("episode_score_sha256"), str)
            and len(task["episode_score_sha256"]) == 64
            and "episode_scores" not in task
            for task in actual_tasks.values()
        ),
    )
    check(
        "raw_targets_retuning_and_retry_are_absent",
        result.get("raw_target_artifact_emitted") is False
        and result.get("retuning_performed") is False
        and result.get("retry_count") == 0,
    )
    check(
        "later_protected_roles_remain_closed",
        result.get("whole_task_holdout_opened") is False
        and result.get("whole_embodiment_holdout_opened") is False
        and result.get("stress_opened") is False,
    )
    check(
        "no_training_deployment_or_physical_authority_occurs",
        result.get("training_executed") is False
        and result.get("hardware_dispatch_performed") is False
        and result.get("deployment_approved") is False
        and result.get("physical_execution_authorized") is False,
    )
    second_open_failed = False
    try:
        execute(ROOT, CALIBRATION_EVIDENCE, POLICY, BUNDLE, MODELS, PRIOR, RESULT)
    except MultitaskWithinDomainEvaluationError as exc:
        second_open_failed = str(exc) == "within-domain role already opened"
    check(
        "second_open_fails_before_mutating_the_certificate",
        second_open_failed and sha256(RESULT) == original_result_hash,
    )
    check(
        "policy_implementation_and_cli_are_bound",
        all(path.exists() for path in (POLICY, ROOT / "src/multitask_within_domain_evaluation.py", ROOT / "evaluate_round671_within_domain.py")),
    )

    evidence = {
        "schema": "worldmodel.round671.within-domain-protected-evaluation-evidence.v1",
        "round": 671,
        "gate": 8,
        "stage": "within_domain_replay_test",
        "status": "pass" if all(row["passed"] for row in checks) else "fail",
        "evaluation_verdict": result["status"],
        "evaluation_accepted": result["accepted"],
        "calibration_evidence_identity": result["calibration_evidence_identity"],
        "within_domain_evaluation_receipt_id": result[
            "within_domain_evaluation_receipt_id"
        ],
        "evaluation_certificate_sha256": original_result_hash,
        "policy_sha256": sha256(POLICY),
        "implementation_sha256": sha256(ROOT / "src/multitask_within_domain_evaluation.py"),
        "cli_sha256": sha256(ROOT / "evaluate_round671_within_domain.py"),
        "episode_count": result["episode_count"],
        "example_count": result["example_count"],
        "accepted_task_count": sum(task["accepted"] for task in actual_tasks.values()),
        "rejected_task_count": sum(not task["accepted"] for task in actual_tasks.values()),
        "retuning_performed": False,
        "retry_count": 0,
        "checks": checks,
        "checks_passed": sum(row["passed"] for row in checks),
        "checks_total": len(checks),
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    unsigned = dict(evidence)
    evidence["evidence_identity"] = hashlib.sha256(canonical(unsigned)).hexdigest()
    EVIDENCE.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
