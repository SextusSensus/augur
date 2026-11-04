from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import canonical_id, freeze_four_system_choices, sha256
from src.round678_protected_comparison_evaluation import (
    Round678EvaluationError,
    consume_outcome_authorization,
    evaluate_opened_outcomes,
    wilson_lower,
)


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_protected_comparison_evaluation.py"
CAMPAIGN = ROOT / "specs/round678_protected_comparison_campaign.json"
OUT = ROOT / "build-round678-comparison/protected-comparison-evaluator-preflight.json"


def rejected(callable_) -> bool:
    try:
        callable_()
    except Round678EvaluationError:
        return True
    return False


def main() -> None:
    episodes = []
    for task_index, task in enumerate(TASKS):
        for index in range(30):
            identity = f"synthetic-{task_index}-{index}"
            episodes.append({"episode_identity": identity, "task_id": task, "request_sha256": hashlib.sha256(identity.encode()).hexdigest()})
    manifest = {"episodes": episodes}
    input_custody = {
        "custody_id": hashlib.sha256(b"input-custody").hexdigest(),
        "protected_outcome_open_count": 0,
        "outcome_fields_present": False,
    }
    choices = []
    for episode_index, episode in enumerate(episodes):
        for provider_index, provider in enumerate(PROVIDERS):
            selected = (episode_index + provider_index) % 8
            scores = [float(-abs(index - selected)) for index in range(8)]
            choices.append({
                "episode_identity": episode["episode_identity"], "provider_id": provider,
                "request_sha256": episode["request_sha256"],
                "provider_artifact_sha256": hashlib.sha256(provider.encode()).hexdigest(),
                "candidate_scores_commitment": canonical_id(scores),
                "selected_candidate_index": selected, "abstention_reason": None,
                "wall_time_ns": 100 + provider_index, "model_calls": int(provider_index < 3),
                "candidate_state_evaluations": 8,
            })
    freeze = freeze_four_system_choices(input_custody, manifest, choices)
    resources = {provider: {"trainable_parameter_count": index, "optimizer_steps": index, "examples_consumed": index, "accelerator_time_seconds": float(index), "peak_memory_bytes": index, "terminal_checkpoint_bytes": index, "resource_scope": "synthetic-preflight"} for index, provider in enumerate(PROVIDERS)}
    freeze["provider_resource_inventory"] = resources
    freeze["provider_resource_inventory_commitment"] = canonical_id(resources)
    freeze["choice_freeze_id"] = canonical_id({key: value for key, value in freeze.items() if key != "choice_freeze_id"})
    outcome_custody_id = hashlib.sha256(b"outcome-custody").hexdigest()
    campaign_sha = sha256(CAMPAIGN)
    evaluator_sha = sha256(MODULE)
    verifier_sha = sha256(ROOT / "src/round678_protected_result_verifier.py")
    auth = {
        "schema": "worldmodel.round678.protected-comparison-authorization.v1", "round": 678,
        "authorized": True, "single_use": True, "campaign_sha256": campaign_sha,
        "evaluator_sha256": evaluator_sha, "evaluation_core_sha256": evaluator_sha,
        "independent_verifier_sha256": verifier_sha, "input_custody_id": input_custody["custody_id"],
        "choice_freeze_id": freeze["choice_freeze_id"], "outcome_custody_id": outcome_custody_id,
        "maximum_outcome_open_count": 1, "retry_authorized": False,
        "authorized_by": "synthetic-preflight-operator", "authorization_nonce": "synthetic-preflight-nonce",
    }
    auth["authorization_id"] = canonical_id(auth)
    false_auth = dict(auth)
    false_auth["authorized"] = False
    false_auth["authorization_id"] = canonical_id({key: value for key, value in false_auth.items() if key != "authorization_id"})
    wrong_freeze_auth = dict(auth)
    wrong_freeze_auth["choice_freeze_id"] = "0" * 64
    wrong_freeze_auth["authorization_id"] = canonical_id({key: value for key, value in wrong_freeze_auth.items() if key != "authorization_id"})
    outcomes = {
        "schema": "worldmodel.round678.opened-candidate-outcomes.v1", "round": 678,
        "outcome_custody_id": outcome_custody_id,
        "episodes": [{
            "episode_identity": episode["episode_identity"], "request_sha256": episode["request_sha256"],
            "candidate_utilities": [float(index) for index in range(8)],
            "candidate_successes": [index == 7 for index in range(8)],
        } for episode in episodes],
    }
    with tempfile.TemporaryDirectory(prefix="round678-evaluator-preflight-") as tmp:
        receipt_path = Path(tmp) / "receipt.json"
        auth_kwargs = dict(campaign_sha256=campaign_sha, evaluator_sha256=evaluator_sha, evaluation_core_sha256=evaluator_sha, independent_verifier_sha256=verifier_sha, input_custody_id=input_custody["custody_id"], choice_freeze_id=freeze["choice_freeze_id"], outcome_custody_id=outcome_custody_id)
        checks = {
            "false_authorization_rejected": rejected(lambda: consume_outcome_authorization(false_auth, receipt_path, **auth_kwargs)),
            "wrong_freeze_authorization_rejected": rejected(lambda: consume_outcome_authorization(wrong_freeze_auth, receipt_path, **auth_kwargs)),
        }
        receipt = consume_outcome_authorization(auth, receipt_path, **auth_kwargs)
        checks["receipt_written_before_open"] = receipt_path.is_file() and receipt["consumed_before_first_outcome_read"] is True
        checks["second_consumption_rejected"] = rejected(lambda: consume_outcome_authorization(auth, receipt_path, **auth_kwargs))
        result_a = evaluate_opened_outcomes(manifest, input_custody, freeze, choices, outcomes, receipt)
        result_b = evaluate_opened_outcomes(manifest, input_custody, freeze, list(reversed(choices)), copy.deepcopy(outcomes), receipt)
        checks["all_four_systems_reported"] = set(result_a["system_summaries"]) == set(PROVIDERS) and result_a["all_four_systems_reported"]
        checks["per_task_and_pooled_metrics"] = all(set(result_a["system_summaries"][provider]["by_task"]) == set(TASKS) and result_a["system_summaries"][provider]["pooled"]["episode_count"] == 90 for provider in PROVIDERS)
        checks["six_pairwise_comparisons"] = len(result_a["paired_differences"]) == 6
        checks["evaluation_order_invariant"] = result_a == result_b
        checks["result_identity_exact"] = result_a["result_id"] == canonical_id({key: value for key, value in result_a.items() if key != "result_id"})
        checks["zero_retry_one_open"] = result_a["retry_authorized"] is False and result_a["protected_outcome_open_count"] == 1
        checks["no_aggregate_winner"] = result_a["single_aggregate_winner_score_reported"] is False
        tampered_choices = copy.deepcopy(choices)
        tampered_choices[0]["selected_candidate_index"] = (tampered_choices[0]["selected_candidate_index"] + 1) % 8
        checks["postfreeze_choice_mutation_rejected"] = rejected(lambda: evaluate_opened_outcomes(manifest, input_custody, freeze, tampered_choices, outcomes, receipt))
        missing_outcome = copy.deepcopy(outcomes)
        missing_outcome["episodes"] = missing_outcome["episodes"][:-1]
        checks["incomplete_outcomes_rejected"] = rejected(lambda: evaluate_opened_outcomes(manifest, input_custody, freeze, choices, missing_outcome, receipt))
        bad_outcome_lineage = copy.deepcopy(outcomes)
        bad_outcome_lineage["episodes"][0]["request_sha256"] = "0" * 64
        checks["outcome_lineage_mutation_rejected"] = rejected(lambda: evaluate_opened_outcomes(manifest, input_custody, freeze, choices, bad_outcome_lineage, receipt))
        nonfinite = copy.deepcopy(outcomes)
        nonfinite["episodes"][0]["candidate_utilities"][0] = float("inf")
        checks["nonfinite_outcome_rejected"] = rejected(lambda: evaluate_opened_outcomes(manifest, input_custody, freeze, choices, nonfinite, receipt))
        wrong_receipt = dict(receipt)
        wrong_receipt["choice_freeze_id"] = "0" * 64
        checks["wrong_receipt_binding_rejected"] = rejected(lambda: evaluate_opened_outcomes(manifest, input_custody, freeze, choices, outcomes, wrong_receipt))
        checks["wilson_probe_valid"] = 0.7 < wilson_lower(80, 100) < 0.8
    evidence = {
        "schema": "worldmodel.round678.protected-comparison-evaluator-preflight.v1", "round": 678,
        "passed": all(checks.values()), "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "module_sha256": evaluator_sha, "campaign_sha256": campaign_sha,
        "synthetic_episode_count": 90, "synthetic_choice_count": 360,
        "real_authorization_consumed": False, "real_outcome_open_count": 0,
        "training_started": False, "hardware_dispatch_count": 0, "percentage_awarded": 0.0,
        "claim_boundary": "Synthetic evaluator mechanics only; no real authorization, outcome, comparison, training, hardware, or deployment evidence.",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "module_sha256", "evidence_id")}, indent=2))
    if not evidence["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
