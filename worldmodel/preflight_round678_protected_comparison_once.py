from __future__ import annotations

import ast
import copy
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import (
    canonical_id,
    freeze_four_system_choices,
    sha256,
    validate_fresh_input_package,
)
from src.round678_protected_comparison_evaluation import (
    Round678EvaluationError,
    consume_outcome_authorization,
    evaluate_opened_outcomes,
    read_authorized_outcome_once,
    validate_outcome_custody,
)
from src.round678_protected_result_verifier import verify_protected_result


ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "run_round678_protected_comparison_once.py"
CORE = ROOT / "src/round678_protected_comparison_evaluation.py"
CAMPAIGN = ROOT / "specs/round678_protected_comparison_campaign.json"
AUTH_TEMPLATE = ROOT / "examples/round678-protected-comparison-authorization.template.json"
CUSTODY_TEMPLATE = ROOT / "examples/round678-protected-outcome-custody.template.json"
OUT = ROOT / "build-round678-comparison/protected-comparison-once-preflight.json"


def rejected(callable_) -> bool:
    try:
        callable_()
    except (Round678EvaluationError, ValueError, KeyError):
        return True
    return False


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="round678-protected-once-") as tmp:
        root = Path(tmp)
        episodes = []
        for task_index, task in enumerate(TASKS):
            for local_index in range(30):
                index = task_index * 30 + local_index
                path = root / f"request-{index:03d}.npz"
                np.savez(path, state=np.zeros((4, 31), np.float32), node_feature_mask=np.ones((4, 31), bool), edge_index=np.zeros((2, 12), np.int64), edge_features=np.zeros((12, 6), np.float32), previous_action=np.zeros(8, np.float32), candidate_actions=np.arange(64, dtype=np.float32).reshape(8, 8), task_geometry=np.zeros(6, np.float32), task_geometry_mask=np.zeros(6, bool), task_id=np.asarray(task), embodiment_id=np.asarray(0, np.int64))
                episodes.append({"episode_identity": f"synthetic-{task_index}-{local_index}", "task_id": task, "reset_identity": f"seed-{index}", "request_path": path.name, "request_sha256": sha256(path)})
        manifest = {"schema": "worldmodel.round678.fresh-comparison-inputs.v1", "round": 678, "role": "protected_comparison", "source_revision": "synthetic-preflight", "source_revision_sha256": hashlib.sha256(b"synthetic-preflight").hexdigest(), "round676_overlap_count": 0, "episode_count": 90, "episodes": episodes}
        input_custody = validate_fresh_input_package(root, manifest)
        choices = []
        for episode_index, episode in enumerate(episodes):
            for provider_index, provider in enumerate(PROVIDERS):
                selected = (episode_index + provider_index) % 8
                choices.append({"episode_identity": episode["episode_identity"], "provider_id": provider, "request_sha256": episode["request_sha256"], "provider_artifact_sha256": hashlib.sha256(provider.encode()).hexdigest(), "candidate_scores_commitment": hashlib.sha256(f"{episode_index}-{provider}".encode()).hexdigest(), "selected_candidate_index": selected, "abstention_reason": None, "wall_time_ns": 100 + provider_index, "model_calls": int(provider_index < 3), "candidate_state_evaluations": 8})
        freeze = freeze_four_system_choices(input_custody, manifest, choices)
        resources = {provider: {"trainable_parameter_count": index, "optimizer_steps": index, "examples_consumed": index, "accelerator_time_seconds": float(index), "peak_memory_bytes": index, "terminal_checkpoint_bytes": index, "resource_scope": "synthetic-preflight"} for index, provider in enumerate(PROVIDERS)}
        freeze["provider_resource_inventory"] = resources
        freeze["provider_resource_inventory_commitment"] = canonical_id(resources)
        freeze["choice_freeze_id"] = canonical_id({key: value for key, value in freeze.items() if key != "choice_freeze_id"})
        outcomes = {"schema": "worldmodel.round678.opened-candidate-outcomes.v1", "round": 678, "episodes": [{"episode_identity": episode["episode_identity"], "request_sha256": episode["request_sha256"], "candidate_utilities": [float(index) for index in range(8)], "candidate_successes": [index == 7 for index in range(8)]} for episode in episodes]}
        outcome_path = root / "held/protected-outcomes.json"
        outcome_path.parent.mkdir()
        outcome_path.write_text(json.dumps(outcomes, separators=(",", ":")) + "\n", encoding="utf-8")
        custody = {"schema": "worldmodel.round678.protected-outcome-custody.v1", "round": 678, "input_custody_id": input_custody["custody_id"], "choice_freeze_id": freeze["choice_freeze_id"], "episode_count": 90, "protected_outcome_path": "held/protected-outcomes.json", "protected_outcome_sha256": sha256(outcome_path), "held_separately_until_choice_freeze": True, "open_count": 0, "retry_authorized": False, "custodian_identity": "synthetic-independent-custodian"}
        custody["outcome_custody_id"] = canonical_id({key: value for key, value in custody.items() if key != "outcome_custody_id"})
        validated = validate_outcome_custody(custody, input_custody_id=input_custody["custody_id"], choice_freeze_id=freeze["choice_freeze_id"], episode_count=90)
        auth = {"schema": "worldmodel.round678.protected-comparison-authorization.v1", "round": 678, "authorized": True, "single_use": True, "campaign_sha256": sha256(CAMPAIGN), "evaluator_sha256": sha256(RUNNER), "evaluation_core_sha256": sha256(CORE), "independent_verifier_sha256": sha256(ROOT / "src/round678_protected_result_verifier.py"), "input_custody_id": input_custody["custody_id"], "choice_freeze_id": freeze["choice_freeze_id"], "outcome_custody_id": custody["outcome_custody_id"], "maximum_outcome_open_count": 1, "retry_authorized": False, "authorized_by": "synthetic-preflight-operator", "authorization_nonce": "synthetic-preflight-nonce"}
        auth["authorization_id"] = canonical_id(auth)
        false_auth = dict(auth); false_auth["authorized"] = False; false_auth["authorization_id"] = canonical_id({key: value for key, value in false_auth.items() if key != "authorization_id"})
        receipt_path = root / "receipt.json"
        kwargs = dict(campaign_sha256=sha256(CAMPAIGN), evaluator_sha256=sha256(RUNNER), evaluation_core_sha256=sha256(CORE), independent_verifier_sha256=sha256(ROOT / "src/round678_protected_result_verifier.py"), input_custody_id=input_custody["custody_id"], choice_freeze_id=freeze["choice_freeze_id"], outcome_custody_id=custody["outcome_custody_id"])
        checks = {"custody_metadata_valid": validated["open_count"] == 0, "false_authorization_rejected": rejected(lambda: consume_outcome_authorization(false_auth, receipt_path, **kwargs))}
        receipt = consume_outcome_authorization(auth, receipt_path, **kwargs)
        checks["receipt_created_before_open"] = receipt_path.is_file() and receipt["consumed_before_first_outcome_read"] is True
        opened = read_authorized_outcome_once(outcome_path, custody, receipt)
        result = evaluate_opened_outcomes(manifest, input_custody, freeze, choices, opened, receipt)
        verification = verify_protected_result(manifest, input_custody, freeze, choices, opened, receipt, result)
        checks.update({"all_four_reported": result["all_four_systems_reported"] and set(result["system_summaries"]) == set(PROVIDERS), "ninety_episodes_exact": result["episode_count"] == 90, "six_paired_comparisons": len(result["paired_differences"]) == 6, "success_metrics_reported": all(result["system_summaries"][provider]["pooled"]["selected_success_observation_count"] == 90 for provider in PROVIDERS), "resource_inventory_reported": result["provider_resource_inventory"] == resources and result["provider_resource_inventory_commitment"] == canonical_id(resources), "one_open_zero_retry": result["protected_outcome_open_count"] == 1 and result["retry_authorized"] is False, "result_identity_exact": result["result_id"] == canonical_id({key: value for key, value in result.items() if key != "result_id"}), "independent_verification_passed": verification["passed"] and verification["checks_passed"] == verification["checks_total"] == 13 and verification["additional_outcome_file_read_count"] == 0, "no_aggregate_winner": result["single_aggregate_winner_score_reported"] is False})
        tampered_result = copy.deepcopy(result)
        tampered_result["system_summaries"]["our_model"]["pooled"]["action_selection_accuracy"] = 1.0
        tampered_result["result_id"] = canonical_id({key: value for key, value in tampered_result.items() if key != "result_id"})
        tampered_verification = verify_protected_result(manifest, input_custody, freeze, choices, opened, receipt, tampered_result)
        checks["tampered_summary_rejected"] = tampered_verification["passed"] is False
        original = outcome_path.read_bytes(); outcome_path.write_bytes(original + b" ")
        checks["postcommit_outcome_mutation_rejected"] = rejected(lambda: read_authorized_outcome_once(outcome_path, custody, receipt))
        outcome_path.write_bytes(original)
        bad_custody = copy.deepcopy(custody); bad_custody["open_count"] = 1; bad_custody["outcome_custody_id"] = canonical_id({key: value for key, value in bad_custody.items() if key != "outcome_custody_id"})
        checks["opened_custody_rejected"] = rejected(lambda: validate_outcome_custody(bad_custody, input_custody_id=input_custody["custody_id"], choice_freeze_id=freeze["choice_freeze_id"], episode_count=90))
    source = RUNNER.read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    consume_line = min(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "consume_outcome_authorization")
    read_calls = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "read_authorized_outcome_once"]
    checks.update({"exactly_one_runner_outcome_read": len(read_calls) == 1, "receipt_precedes_outcome_read": consume_line < read_calls[0].lineno, "runner_has_no_optimizer_training_or_hardware": all(token not in source for token in ("torch.optim", ".backward(", "optimizer.step", "hardware_dispatch")), "false_authorization_template": json.loads(AUTH_TEMPLATE.read_text(encoding="utf-8"))["authorized"] is False, "custody_template_zero_open": json.loads(CUSTODY_TEMPLATE.read_text(encoding="utf-8"))["open_count"] == 0})
    evidence = {"schema": "worldmodel.round678.protected-comparison-once-preflight.v1", "round": 678, "passed": all(checks.values()), "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "runner_sha256": sha256(RUNNER), "evaluation_core_sha256": sha256(CORE), "independent_verifier_sha256": sha256(ROOT / "src/round678_protected_result_verifier.py"), "synthetic_episode_count": 90, "synthetic_choice_count": 360, "real_outcome_open_count": 0, "training_executed": False, "hardware_dispatch_count": 0, "percentage_awarded": 0.0, "claim_boundary": "Synthetic one-open mechanics only; no real outcome, comparison, capability, hardware, safety, or deployment evidence."}
    evidence["evidence_id"] = canonical_id(evidence)
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "runner_sha256", "evidence_id")}, indent=2))
    if not evidence["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2)); raise SystemExit(1)


if __name__ == "__main__":
    main()
