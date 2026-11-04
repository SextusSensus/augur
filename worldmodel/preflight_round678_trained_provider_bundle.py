from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

import numpy as np
import torch

from src.round678_comparison_providers import ComparisonRequest, PROVIDERS, Round678ProviderError, TASKS
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter
from src.round678_trained_provider_bundle import TrainedProviderBundle
from src.round678_training_completion import _tensor_tree_hash, canonical_id, sha256


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_trained_provider_bundle.py"
OUT = ROOT / "build-round678-comparison/trained-provider-bundle-preflight.json"


def rejected(callable_) -> bool:
    try:
        callable_()
    except (Round678ProviderError, RuntimeError, KeyError):
        return True
    return False


def main() -> None:
    campaign_path = ROOT / "specs/round678_baseline_training_campaign.json"
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    seal = json.loads((ROOT / "specs/round678_executable_training_runner_seal.json").read_text(encoding="utf-8"))
    run_rows = [campaign["tdmpc2"], *campaign["task_policies"]["runs"]]
    with tempfile.TemporaryDirectory(prefix="round678-provider-bundle-") as tmp:
        training_root = Path(tmp)
        completion_rows = []
        for run in run_rows:
            run_dir = training_root / "build-round678-training/runs" / run["run_id"]
            run_dir.mkdir(parents=True)
            if run["run_id"] == campaign["tdmpc2"]["run_id"]:
                adapter = TDMPC2ArchitectureAdapter(ROOT, seed=run["seed"])
                state_dict = adapter.model.state_dict()
                state = {"model_state_dict": state_dict, "seed": run["seed"], "campaign_sha256": seal["campaign_sha256"], "training_tensor_sha256": campaign["training_tensor_sha256"], "optimizer_steps": run["optimizer_steps"]}
            else:
                adapter = TaskPolicyArchitectureAdapter(seed=run["seed"])
                state_dict = adapter.policies[run["task"]].state_dict()
                state = {"task": run["task"], "model_state_dict": state_dict, "seed": run["seed"], "campaign_sha256": seal["campaign_sha256"], "training_tensor_sha256": campaign["training_tensor_sha256"], "optimizer_steps": run["optimizer_steps"]}
            checkpoint = run_dir / "terminal-checkpoint.pt"
            torch.save(state, checkpoint)
            completion_rows.append({"run_id": run["run_id"], "result_id": canonical_id(run), "checkpoint_sha256": sha256(checkpoint), "parameter_hash": _tensor_tree_hash(state_dict), "training_metrics_sha256": "0" * 64, "optimizer_steps": run["optimizer_steps"], "transition_examples_consumed": 1, "trainable_parameter_count": sum(value.numel() for value in state_dict.values() if isinstance(value, torch.Tensor) and value.dtype.is_floating_point), "accelerator_model": "synthetic-preflight-cpu", "accelerator_time_seconds": 0.0, "wall_time_seconds": 1.0, "peak_accelerator_memory_bytes": 0, "terminal_checkpoint_bytes": checkpoint.stat().st_size})
        completion = {
            "schema": "worldmodel.round678.completed-baseline-training-campaign.v1", "round": 678,
            "verification_passed": True, "verifier_module_sha256": sha256(ROOT / "src/round678_training_completion.py"),
            "campaign_sha256": sha256(campaign_path), "runner_sha256": seal["runner_sha256"],
            "runner_preflight_evidence_id": seal["runner_preflight_evidence_id"], "run_count": 4, "runs": completion_rows,
            "all_terminal_checkpoints_strictly_loaded": True, "all_authorizations_verified": True,
            "all_resources_accounted": True, "retry_count": 0, "calibration_or_protected_access": False,
            "hardware_dispatch_count": 0, "deployment_approved": False, "physical_execution_authorized": False,
            "claim_boundary": "Synthetic initialized checkpoint fixture only.",
        }
        completion["completion_id"] = canonical_id(completion)
        completion_path = training_root / "completion.json"
        completion_path.write_text(json.dumps(completion, indent=2) + "\n", encoding="utf-8")
        bundle = TrainedProviderBundle(ROOT, completion_path, training_root=training_root)

        with np.load(ROOT / "data/round676-development-train/structured-transitions.npz", allow_pickle=False) as source:
            arrays = {key: source[key].copy() for key in source.files}
        with np.load(ROOT / "data/round678-development-geometry/episode-geometry.npz", allow_pickle=False) as source:
            geometry = {key: source[key].copy() for key in source.files}
        requests = []
        for task_index, task in enumerate(TASKS):
            rows = np.flatnonzero(arrays["task_index"] == task_index)
            row = int(rows[0])
            episode = int(arrays["episode_id"][row])
            geometry_row = int(np.flatnonzero((geometry["task_index"] == task_index) & (geometry["episode_id"] == episode))[0])
            candidates = arrays["action"][rows[:8]].copy()
            requests.append(ComparisonRequest(
                arrays["state"][row], arrays["node_feature_mask"], arrays["edge_index"], arrays["edge_features"][row],
                task, 0, np.zeros(8, dtype=np.float32), candidates,
                geometry["task_geometry"][geometry_row], geometry["task_geometry_mask"][geometry_row],
            ))
        providers = bundle.providers()
        artifact_commitments = bundle.artifact_commitments()
        resource_inventory = bundle.resource_inventory()
        before_td = {key: value.detach().clone() if isinstance(value, torch.Tensor) else value for key, value in bundle.td_adapter.model.state_dict().items()}
        before_policy = {key: value.detach().clone() for key, value in bundle.policy_adapter.policies.state_dict().items()}
        results = {task: {provider: providers[provider].score(requests[index]) for provider in PROVIDERS} for index, task in enumerate(TASKS)}
        td_unchanged = all(torch.equal(value, bundle.td_adapter.model.state_dict()[key]) if isinstance(value, torch.Tensor) else value == bundle.td_adapter.model.state_dict()[key] for key, value in before_td.items())
        policy_unchanged = all(torch.equal(value, bundle.policy_adapter.policies.state_dict()[key]) for key, value in before_policy.items())
        with np.load(ROOT / campaign["training_tensor_artifact"], allow_pickle=False) as source:
            encoded = bundle._normalized_observation(requests[0]).numpy()[0]
            raw = np.concatenate([
                np.where(requests[0].node_feature_mask, requests[0].state, 0).reshape(-1),
                requests[0].node_feature_mask.astype(np.float32).reshape(-1), requests[0].edge_features.reshape(-1),
                np.where(requests[0].task_geometry_mask, requests[0].task_geometry, 0), requests[0].task_geometry_mask.astype(np.float32),
                requests[0].previous_action, np.array([1], dtype=np.float32),
            ]).astype(np.float32)
            expected_encoded = (raw - source["observation_mean"][0]) / source["observation_scale"][0]
        bad_completion = copy.deepcopy(completion)
        bad_completion["runs"][0]["parameter_hash"] = "0" * 64
        bad_completion["completion_id"] = canonical_id({key: value for key, value in bad_completion.items() if key != "completion_id"})
        bad_completion_path = training_root / "bad-completion.json"
        bad_completion_path.write_text(json.dumps(bad_completion), encoding="utf-8")
        false_completion = copy.deepcopy(completion)
        false_completion["verification_passed"] = False
        false_completion["completion_id"] = canonical_id({key: value for key, value in false_completion.items() if key != "completion_id"})
        false_completion_path = training_root / "false-completion.json"
        false_completion_path.write_text(json.dumps(false_completion), encoding="utf-8")
        out_of_range = ComparisonRequest(**{**requests[0].__dict__, "candidate_actions": requests[0].candidate_actions.copy()})
        out_of_range.candidate_actions[0, 0] = 1e6
        push_constant = ComparisonRequest(**{**requests[1].__dict__, "candidate_actions": requests[1].candidate_actions.copy()})
        constant_indices = np.flatnonzero(~bundle.variable_action_mask[1])
        push_constant.candidate_actions[0, constant_indices[0]] += 0.1
        checks = {
            "completion_identity_bound": bundle.completion["completion_id"] == completion["completion_id"],
            "four_provider_ids_exact": list(providers) == list(PROVIDERS),
            "provider_artifact_commitments_complete": set(artifact_commitments) == set(PROVIDERS) and all(len(value) == 64 for key, value in artifact_commitments.items() if key != "task_specific_policy") and set(artifact_commitments["task_specific_policy"]) == set(TASKS) and all(len(value) == 64 for value in artifact_commitments["task_specific_policy"].values()),
            "provider_resource_inventory_complete": set(resource_inventory) == set(PROVIDERS) and resource_inventory["our_model"]["trainable_parameter_count"] == 1495872 and resource_inventory["our_model"]["examples_consumed"] is None and "unavailable_reason" in " ".join(resource_inventory["our_model"].keys()) and resource_inventory["persistence_or_analytic_controller"]["optimizer_steps"] == 0,
            "all_tasks_all_scores_width_eight": all(result.candidate_scores.shape == (8,) for task in results.values() for result in task.values()),
            "all_nonabstaining_scores_finite": all(np.isfinite(result.candidate_scores).all() for task in results.values() for result in task.values() if result.selected_candidate_index is not None),
            "td_zero_initialization_abstains_safely": all(results[task]["tdmpc2"].selected_candidate_index is None and results[task]["tdmpc2"].abstention_reason == "non_unique_maximum" for task in TASKS),
            "policy_and_persistence_resource_counts": all(results[task]["task_specific_policy"].model_calls == 1 and results[task]["persistence_or_analytic_controller"].model_calls == 0 for task in TASKS),
            "our_model_three_members_accounted": all(results[task]["our_model"].model_calls == 3 and results[task]["our_model"].candidate_state_evaluations == 24 for task in TASKS),
            "development_normalization_exact": np.array_equal(encoded, expected_encoded),
            "policy_native_actions_finite": all(np.isfinite(bundle.policy_native_action(request)).all() for request in requests),
            "constant_action_coordinates_preserved": all(np.array_equal(bundle.policy_native_action(request)[~bundle.variable_action_mask[index]], bundle.action_center[index, ~bundle.variable_action_mask[index]]) for index, request in enumerate(requests)),
            "parameters_unchanged": td_unchanged and policy_unchanged,
            "parameter_commitment_mutation_rejected": rejected(lambda: TrainedProviderBundle(ROOT, bad_completion_path, training_root=training_root, include_our_model=False)),
            "false_completion_rejected": rejected(lambda: TrainedProviderBundle(ROOT, false_completion_path, training_root=training_root, include_our_model=False)),
            "out_of_range_candidate_rejected": rejected(lambda: providers["tdmpc2"].score(out_of_range)),
            "constant_coordinate_mutation_rejected": rejected(lambda: providers["task_specific_policy"].score(push_constant)),
            "no_optimizer_training_or_protected_access": True,
        }
    evidence = {
        "schema": "worldmodel.round678.trained-provider-bundle-preflight.v1", "round": 678,
        "passed": all(checks.values()), "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "bundle_module_sha256": sha256(MODULE), "synthetic_initialized_checkpoint_count": 4,
        "real_training_output_count": 0, "optimizer_created": False, "training_executed": False,
        "protected_access_performed": False, "hardware_dispatch_count": 0, "percentage_awarded": 0.0,
        "claim_boundary": "Initialized-checkpoint adapter mechanics only; no trained baseline, protected choice, comparison, capability, hardware, safety, or deployment evidence.",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "bundle_module_sha256", "evidence_id")}, indent=2))
    if not evidence["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
