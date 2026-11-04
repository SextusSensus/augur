from __future__ import annotations

import ast
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_choice_execution import (
    Round678ChoiceExecutionError,
    consume_choice_authorization,
    execute_and_freeze_choices,
)
from src.round678_comparison_providers import PROVIDERS, ProviderResult, TASKS
from src.round678_protected_comparison_custody import (
    Round678CustodyError,
    canonical_id,
    sha256,
    validate_fresh_input_package,
)


ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "run_round678_four_system_choice_freeze.py"
CORE = ROOT / "src/round678_choice_execution.py"
BUNDLE = ROOT / "src/round678_trained_provider_bundle.py"
TEMPLATE = ROOT / "examples/round678-four-system-choice-authorization.template.json"
OUT = ROOT / "build-round678-comparison/four-system-choice-runner-preflight.json"


class FakeProvider:
    def __init__(self, provider_id: str, provider_index: int):
        self.provider_id = provider_id
        self.provider_index = provider_index

    def score(self, request):
        scores = np.arange(8, dtype=np.float64) + self.provider_index / 10
        return ProviderResult(self.provider_id, scores, 7, None, 100 + self.provider_index, int(self.provider_index < 3), 8, self.provider_index == 3)


def rejected(callable_) -> bool:
    try:
        callable_()
    except (Round678ChoiceExecutionError, Round678CustodyError, KeyError):
        return True
    return False


def main() -> None:
    runner_sha = sha256(RUNNER)
    bundle_sha = sha256(BUNDLE)
    with tempfile.TemporaryDirectory(prefix="round678-choice-runner-") as tmp:
        root = Path(tmp)
        episodes = []
        for task_index, task in enumerate(TASKS):
            for local_index in range(30):
                episode_index = task_index * 30 + local_index
                request_path = root / f"request-{episode_index:03d}.npz"
                np.savez(
                    request_path,
                    state=np.zeros((4, 31), dtype=np.float32), node_feature_mask=np.ones((4, 31), dtype=np.bool_),
                    edge_index=np.zeros((2, 12), dtype=np.int64), edge_features=np.zeros((12, 6), dtype=np.float32),
                    previous_action=np.zeros(8, dtype=np.float32), candidate_actions=np.arange(64, dtype=np.float32).reshape(8, 8) / 64,
                    task_geometry=np.zeros(6, dtype=np.float32), task_geometry_mask=np.zeros(6, dtype=np.bool_),
                    task_id=np.asarray(task), embodiment_id=np.asarray(0, dtype=np.int64),
                )
                episodes.append({"episode_identity": f"synthetic-{task_index}-{local_index}", "task_id": task, "reset_identity": f"seed-{episode_index}", "request_path": request_path.name, "request_sha256": sha256(request_path)})
        manifest = {
            "schema": "worldmodel.round678.fresh-comparison-inputs.v1", "round": 678,
            "role": "protected_comparison", "source_revision": "synthetic-preflight",
            "source_revision_sha256": hashlib.sha256(b"synthetic-preflight").hexdigest(),
            "round676_overlap_count": 0, "episode_count": 90, "episodes": episodes,
        }
        manifest_path = root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        custody = validate_fresh_input_package(root, manifest)
        completion_id = hashlib.sha256(b"synthetic-completion").hexdigest()
        auth = {
            "schema": "worldmodel.round678.four-system-choice-authorization.v1", "round": 678,
            "authorized": True, "single_use": True, "runner_sha256": runner_sha,
            "choice_core_sha256": sha256(CORE),
            "provider_bundle_sha256": bundle_sha, "completion_id": completion_id,
            "input_manifest_sha256": sha256(manifest_path), "input_custody_id": custody["custody_id"],
            "episode_count": 90, "protected_outcome_open_authorized": False,
            "hardware_dispatch_authorized": False, "retry_authorized": False,
            "authorized_by": "synthetic-preflight-operator", "authorization_nonce": "synthetic-preflight-nonce",
        }
        auth["authorization_id"] = canonical_id(auth)
        false_auth = dict(auth)
        false_auth["authorized"] = False
        false_auth["authorization_id"] = canonical_id({key: value for key, value in false_auth.items() if key != "authorization_id"})
        receipt_path = root / "choice-receipt.json"
        kwargs = dict(runner_sha256=runner_sha, choice_core_sha256=sha256(CORE), provider_bundle_sha256=bundle_sha, completion_id=completion_id, input_manifest_sha256=sha256(manifest_path), input_custody_id=custody["custody_id"], episode_count=90)
        checks = {
            "false_authorization_rejected": rejected(lambda: consume_choice_authorization(false_auth, receipt_path, **kwargs)),
        }
        receipt = consume_choice_authorization(auth, receipt_path, **kwargs)
        checks["receipt_created_before_execution"] = receipt_path.is_file() and receipt["consumed_before_provider_loading_or_execution"] is True
        checks["second_consumption_rejected"] = rejected(lambda: consume_choice_authorization(auth, receipt_path, **kwargs))
        providers = {provider: FakeProvider(provider, index) for index, provider in enumerate(PROVIDERS)}
        provider_artifacts = {provider: hashlib.sha256(provider.encode()).hexdigest() for provider in PROVIDERS}
        provider_resources = {provider: {"trainable_parameter_count": index, "optimizer_steps": index, "examples_consumed": index, "accelerator_time_seconds": float(index), "peak_memory_bytes": index, "terminal_checkpoint_bytes": index, "resource_scope": "synthetic-preflight"} for index, provider in enumerate(PROVIDERS)}
        choices, freeze = execute_and_freeze_choices(root, manifest, custody, providers, provider_artifacts, provider_resources, receipt)
        choices_reversed, freeze_reversed = execute_and_freeze_choices(root, manifest, custody, providers, provider_artifacts, provider_resources, receipt)
        checks.update({
            "exact_360_choices": len(choices) == 360 and freeze["choice_count"] == 360,
            "exact_360_provider_executions": freeze["provider_execution_count"] == 360,
            "all_four_complete": freeze["all_four_systems_complete"] is True and freeze["provider_ids"] == list(PROVIDERS),
            "every_request_provider_pair_unique": len({(row["episode_identity"], row["provider_id"]) for row in choices}) == 360,
            "score_commitments_present": all(isinstance(row["candidate_scores_commitment"], str) and len(row["candidate_scores_commitment"]) == 64 for row in choices),
            "resource_fields_recorded": all(row["wall_time_ns"] >= 0 and row["model_calls"] >= 0 and row["candidate_state_evaluations"] == 8 for row in choices),
            "freeze_identity_exact": freeze["choice_freeze_id"] == canonical_id({key: value for key, value in freeze.items() if key != "choice_freeze_id"}),
            "deterministic_choice_content": [{key: value for key, value in row.items() if key != "wall_time_ns"} for row in choices] == [{key: value for key, value in row.items() if key != "wall_time_ns"} for row in choices_reversed],
            "zero_outcome_open_and_retry": freeze["protected_outcome_open_count_at_freeze"] == 0 and freeze["retry_authorized"] is False,
            "authorization_and_receipt_bound": freeze["choice_authorization_id"] == auth["authorization_id"] and freeze["choice_receipt_id"] == receipt["receipt_id"],
            "resource_inventory_committed": freeze["provider_resource_inventory"] == provider_resources and freeze["provider_resource_inventory_commitment"] == canonical_id(provider_resources),
        })
        wrong_provider_order = {provider: providers[provider] for provider in reversed(PROVIDERS)}
        checks["provider_order_mutation_rejected"] = rejected(lambda: execute_and_freeze_choices(root, manifest, custody, wrong_provider_order, provider_artifacts, provider_resources, receipt))
        missing_artifact = dict(provider_artifacts)
        del missing_artifact["tdmpc2"]
        checks["missing_provider_artifact_rejected"] = rejected(lambda: execute_and_freeze_choices(root, manifest, custody, providers, missing_artifact, provider_resources, receipt))
        missing_resources = dict(provider_resources)
        del missing_resources["tdmpc2"]
        checks["missing_provider_resources_rejected"] = rejected(lambda: execute_and_freeze_choices(root, manifest, custody, providers, provider_artifacts, missing_resources, receipt))
        wrong_receipt = dict(receipt)
        wrong_receipt["provider_execution_budget"] -= 1
        checks["execution_budget_mutation_rejected"] = rejected(lambda: execute_and_freeze_choices(root, manifest, custody, providers, provider_artifacts, provider_resources, wrong_receipt))
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    tree = ast.parse(RUNNER.read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    consume_line = min(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "consume_choice_authorization")
    bundle_line = min(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "TrainedProviderBundle")
    source = RUNNER.read_text(encoding="utf-8")
    checks.update({
        "false_public_template": template["authorized"] is False and template["single_use"] is True and template["retry_authorized"] is False,
        "receipt_before_provider_bundle": consume_line < bundle_line,
        "runner_calls_fresh_input_validator": "validate_fresh_input_package" in source,
        "runner_has_no_optimizer_or_training": all(token not in source for token in ("torch.optim", ".backward(", "optimizer.step", ".train()")),
        "runner_has_no_outcome_loader": "opened-candidate-outcomes" not in source and "evaluate_opened_outcomes" not in source,
    })
    evidence = {
        "schema": "worldmodel.round678.four-system-choice-runner-preflight.v1", "round": 678,
        "passed": all(checks.values()), "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "runner_sha256": runner_sha, "choice_core_sha256": sha256(CORE), "provider_bundle_sha256": bundle_sha,
        "synthetic_episode_count": 90, "synthetic_choice_count": 360,
        "real_provider_execution_count": 0, "training_executed": False, "protected_outcome_open_count": 0,
        "hardware_dispatch_count": 0, "percentage_awarded": 0.0,
        "claim_boundary": "Synthetic outcome-blind choice mechanics only; no trained checkpoint choice, protected outcome, comparison, hardware, safety, or deployment evidence.",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "runner_sha256", "evidence_id")}, indent=2))
    if not evidence["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
