"""Completion-bound provider bundle for Round 678 protected choice generation."""
from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns
from typing import Any

import numpy as np
import torch

from src.round678_comparison_providers import (
    ComparisonRequest,
    ProviderResult,
    Round678ProviderError,
    TDMPC2Provider,
    TASKS,
    WorldModelProvider,
    validate_request,
)
from src.round678_observation_encoding import encode_observation
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_task_utility import prospective_task_utility
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter
from src.round678_training_completion import _tensor_tree_hash, canonical_id, sha256


class TrainedProviderBundle:
    """Load only four checkpoints admitted by the independent completion gate."""

    def __init__(self, root: Path, completion_path: Path, *, include_our_model: bool = True, training_root: Path | None = None):
        self.root = Path(root)
        self.training_root = self.root if training_root is None else Path(training_root)
        completion_path = Path(completion_path)
        self.completion = json.loads(completion_path.read_text(encoding="utf-8"))
        unsigned = {key: value for key, value in self.completion.items() if key != "completion_id"}
        verifier_path = self.root / "src/round678_training_completion.py"
        if self.completion.get("schema") != "worldmodel.round678.completed-baseline-training-campaign.v1" or self.completion.get("round") != 678 or self.completion.get("verification_passed") is not True:
            raise Round678ProviderError("training completion status differs")
        if self.completion.get("completion_id") != canonical_id(unsigned) or self.completion.get("verifier_module_sha256") != sha256(verifier_path):
            raise Round678ProviderError("training completion identity or verifier differs")
        if self.completion.get("run_count") != 4 or self.completion.get("retry_count") != 0 or self.completion.get("calibration_or_protected_access") is not False:
            raise Round678ProviderError("training completion authority boundary differs")
        if any(self.completion.get(key) is not True for key in ("all_terminal_checkpoints_strictly_loaded", "all_authorizations_verified", "all_resources_accounted")):
            raise Round678ProviderError("training completion verification gates differ")
        campaign = json.loads((self.root / "specs/round678_baseline_training_campaign.json").read_text(encoding="utf-8"))
        if self.completion.get("campaign_sha256") != sha256(self.root / "specs/round678_baseline_training_campaign.json"):
            raise Round678ProviderError("training campaign differs")
        tensor_path = self.root / campaign["training_tensor_artifact"]
        if sha256(tensor_path) != campaign["training_tensor_sha256"]:
            raise Round678ProviderError("development normalization artifact differs")
        with np.load(tensor_path, allow_pickle=False) as source:
            self.observation_mean = source["observation_mean"].copy()
            self.observation_scale = source["observation_scale"].copy()
            self.action_center = source["action_center"].copy()
            self.action_half_range = source["action_half_range"].copy()
            self.variable_action_mask = source["variable_action_mask"].copy()
        if self.observation_mean.shape != (3, 341) or self.action_center.shape != (3, 8):
            raise Round678ProviderError("normalization shapes differ")
        completed = {row["run_id"]: row for row in self.completion["runs"]}
        expected_ids = [campaign["tdmpc2"]["run_id"], *[row["run_id"] for row in campaign["task_policies"]["runs"]]]
        if set(completed) != set(expected_ids):
            raise Round678ProviderError("completed run inventory differs")
        if len({row.get("parameter_hash") for row in completed.values()}) != 4:
            raise Round678ProviderError("completed parameter commitments are not unique")
        self._completed_rows = completed
        self._campaign = campaign

        td_run = campaign["tdmpc2"]
        td_row = completed[td_run["run_id"]]
        td_checkpoint = self._checkpoint(td_run, td_row, campaign)
        self.td_adapter = TDMPC2ArchitectureAdapter(self.root, seed=td_run["seed"])
        self.td_adapter.model.load_state_dict(td_checkpoint["model_state_dict"], strict=True)
        self.td_adapter.model.eval()

        self.policy_adapter = TaskPolicyArchitectureAdapter(seed=678000)
        for run in campaign["task_policies"]["runs"]:
            checkpoint = self._checkpoint(run, completed[run["run_id"]], campaign)
            if checkpoint.get("task") != run["task"]:
                raise Round678ProviderError("task-policy checkpoint task differs")
            self.policy_adapter.policies[run["task"]].load_state_dict(checkpoint["model_state_dict"], strict=True)
        self.policy_adapter.policies.eval()
        self.our_adapter = FrozenRound676EnsembleAdapter(self.root) if include_our_model else None

    def _checkpoint(self, run: dict[str, Any], completion_row: dict[str, Any], campaign: dict[str, Any]) -> dict[str, Any]:
        run_id = run["run_id"]
        path = self.training_root / "build-round678-training/runs" / run_id / "terminal-checkpoint.pt"
        if not path.is_file() or sha256(path) != completion_row.get("checkpoint_sha256"):
            raise Round678ProviderError("completed checkpoint bytes differ")
        checkpoint = torch.load(path, map_location="cpu", weights_only=False)
        if checkpoint.get("seed") != run["seed"] or checkpoint.get("optimizer_steps") != run["optimizer_steps"] or checkpoint.get("campaign_sha256") != self.completion["campaign_sha256"] or checkpoint.get("training_tensor_sha256") != campaign["training_tensor_sha256"]:
            raise Round678ProviderError("completed checkpoint metadata differs")
        if _tensor_tree_hash(checkpoint.get("model_state_dict")) != completion_row.get("parameter_hash"):
            raise Round678ProviderError("completed checkpoint parameter commitment differs")
        return checkpoint

    def _normalized_observation(self, request: ComparisonRequest) -> torch.Tensor:
        task = TASKS.index(request.task_id)
        encoded = encode_observation(request)
        normalized = (encoded - self.observation_mean[task]) / self.observation_scale[task]
        if not np.isfinite(normalized).all():
            raise Round678ProviderError("normalized observation is nonfinite")
        return torch.from_numpy(normalized.astype(np.float32)).unsqueeze(0)

    def _normalized_candidates(self, request: ComparisonRequest) -> torch.Tensor:
        task = TASKS.index(request.task_id)
        actions = np.asarray(request.candidate_actions, dtype=np.float32)
        variable = self.variable_action_mask[task]
        if np.any(np.abs(actions[:, ~variable] - self.action_center[task, ~variable]) > 1e-6):
            raise Round678ProviderError("constant action coordinate differs from development controller semantics")
        normalized = np.zeros_like(actions)
        normalized[:, variable] = (actions[:, variable] - self.action_center[task, variable]) / self.action_half_range[task, variable]
        if not np.isfinite(normalized).all() or np.any(np.abs(normalized) > 1.00001):
            raise Round678ProviderError("candidate action lies outside frozen normalization range")
        return torch.from_numpy(normalized)

    def tdmpc2_candidate_scores(self, request: ComparisonRequest) -> np.ndarray:
        obs = self._normalized_observation(request)
        actions = self._normalized_candidates(request)
        task = torch.tensor([TASKS.index(request.task_id)], dtype=torch.long)
        with torch.inference_mode():
            z = self.td_adapter.model.encode(obs, task).repeat(8, 1)
            tasks = task.repeat(8)
            logits = self.td_adapter.model.Q(z, actions, tasks, return_type="all")
            decoded = self.td_adapter._math.two_hot_inv(logits.reshape(-1, self.td_adapter.cfg.num_bins), self.td_adapter.cfg).reshape(self.td_adapter.cfg.num_q, 8, 1)
        return decoded.mean(dim=0).squeeze(-1).cpu().numpy().astype(np.float64)

    def policy_native_action(self, request: ComparisonRequest) -> np.ndarray:
        task_index = TASKS.index(request.task_id)
        with torch.inference_mode():
            normalized = self.policy_adapter.policies[request.task_id](self._normalized_observation(request))[0].cpu().numpy()
        variable = self.variable_action_mask[task_index]
        native = self.action_center[task_index].copy()
        native[variable] += normalized[variable] * self.action_half_range[task_index, variable]
        return native.astype(np.float64)

    def policy_normalized_action(self, request: ComparisonRequest) -> np.ndarray:
        with torch.inference_mode():
            normalized = self.policy_adapter.policies[request.task_id](self._normalized_observation(request))[0]
        return normalized.cpu().numpy().astype(np.float64)

    def providers(self) -> dict[str, object]:
        if self.our_adapter is None:
            raise Round678ProviderError("our-model adapter was intentionally omitted")
        return {
            "our_model": WorldModelProvider(self.our_adapter.predict_members, prospective_task_utility),
            "tdmpc2": TDMPC2Provider(self.tdmpc2_candidate_scores),
            "task_specific_policy": _NormalizedTaskPolicyProvider(self),
            "persistence_or_analytic_controller": _NormalizedPersistenceProvider(self),
        }

    def artifact_commitments(self) -> dict[str, str | dict[str, str]]:
        custody = json.loads((self.root / "build-round676-evaluation/evaluation-custody.json").read_text(encoding="utf-8"))
        ensemble_hashes = [row["checkpoint_sha256"] for row in custody["models"] if row["run_id"] in self.our_adapter.member_ids]
        if len(ensemble_hashes) != 3:
            raise Round678ProviderError("our-model checkpoint commitment inventory differs")
        td_run = self._campaign["tdmpc2"]
        policy_by_task = {run["task"]: self._completed_rows[run["run_id"]]["checkpoint_sha256"] for run in self._campaign["task_policies"]["runs"]}
        return {
            "our_model": canonical_id({"checkpoint_sha256": sorted(ensemble_hashes), "adapter_sha256": sha256(self.root / "src/round678_round676_adapter.py"), "utility_sha256": sha256(self.root / "src/round678_task_utility.py")}),
            "tdmpc2": self._completed_rows[td_run["run_id"]]["checkpoint_sha256"],
            "task_specific_policy": policy_by_task,
            "persistence_or_analytic_controller": sha256(Path(__file__)),
        }

    def resource_inventory(self) -> dict[str, dict[str, Any]]:
        custody = json.loads((self.root / "build-round676-evaluation/evaluation-custody.json").read_text(encoding="utf-8"))
        primary = [row for row in custody["models"] if row["run_id"] in self.our_adapter.member_ids]
        if len(primary) != 3:
            raise Round678ProviderError("our-model resource inventory differs")
        td_run = self._campaign["tdmpc2"]
        td = self._completed_rows[td_run["run_id"]]
        policy_rows = [self._completed_rows[run["run_id"]] for run in self._campaign["task_policies"]["runs"]]
        return {
            "our_model": {
                "trainable_parameter_count": 3 * 498624,
                "optimizer_steps": 3 * 6000,
                "examples_consumed": None,
                "examples_consumed_unavailable_reason": "historical Round 676 logs bind batches and scheduled variable rollout horizons but do not retain one unambiguous transition-example total",
                "accelerator_time_seconds": None,
                "accelerator_time_unavailable_reason": "historical Round 676 terminal results did not retain accelerator time",
                "peak_memory_bytes": None,
                "peak_memory_unavailable_reason": "historical Round 676 terminal results did not retain peak memory",
                "terminal_checkpoint_bytes": sum((self.root / row["checkpoint_path"]).stat().st_size for row in primary),
                "resource_scope": "three deployed ranked ensemble members only",
            },
            "tdmpc2": {
                "trainable_parameter_count": td["trainable_parameter_count"],
                "optimizer_steps": td["optimizer_steps"],
                "examples_consumed": td["transition_examples_consumed"],
                "accelerator_time_seconds": td["accelerator_time_seconds"],
                "peak_memory_bytes": td["peak_accelerator_memory_bytes"],
                "terminal_checkpoint_bytes": td["terminal_checkpoint_bytes"],
                "accelerator_model": td["accelerator_model"],
                "resource_scope": "single frozen TD-MPC2 run",
            },
            "task_specific_policy": {
                "trainable_parameter_count": sum(row["trainable_parameter_count"] for row in policy_rows),
                "optimizer_steps": sum(row["optimizer_steps"] for row in policy_rows),
                "examples_consumed": sum(row["transition_examples_consumed"] for row in policy_rows),
                "accelerator_time_seconds": sum(row["accelerator_time_seconds"] for row in policy_rows),
                "peak_memory_bytes": max(row["peak_accelerator_memory_bytes"] for row in policy_rows),
                "terminal_checkpoint_bytes": sum(row["terminal_checkpoint_bytes"] for row in policy_rows),
                "accelerator_models": [row["accelerator_model"] for row in policy_rows],
                "resource_scope": "sum across three independently trained task policies; peak memory is maximum run peak",
            },
            "persistence_or_analytic_controller": {
                "trainable_parameter_count": 0,
                "optimizer_steps": 0,
                "examples_consumed": 0,
                "accelerator_time_seconds": 0.0,
                "peak_memory_bytes": 0,
                "terminal_checkpoint_bytes": 0,
                "resource_scope": "nonlearned frozen persistence controller",
            },
        }


def _finish(provider_id: str, scores: np.ndarray, started: int, *, model_calls: int, fallback: bool) -> ProviderResult:
    values = np.asarray(scores, dtype=np.float64)
    elapsed = perf_counter_ns() - started
    if values.shape != (8,) or not np.isfinite(values).all():
        return ProviderResult(provider_id, np.full(8, np.nan), None, "invalid_candidate_scores", elapsed, model_calls, 8, fallback)
    winners = np.flatnonzero(values == np.max(values))
    if len(winners) != 1:
        return ProviderResult(provider_id, values, None, "non_unique_maximum", elapsed, model_calls, 8, fallback)
    return ProviderResult(provider_id, values, int(winners[0]), None, elapsed, model_calls, 8, fallback)


class _NormalizedTaskPolicyProvider:
    provider_id = "task_specific_policy"

    def __init__(self, bundle: TrainedProviderBundle):
        self.bundle = bundle

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        candidates = self.bundle._normalized_candidates(request).numpy()
        action = self.bundle.policy_normalized_action(request)
        return _finish(self.provider_id, -np.sum((candidates - action) ** 2, axis=1), started, model_calls=1, fallback=False)


class _NormalizedPersistenceProvider:
    provider_id = "persistence_or_analytic_controller"

    def __init__(self, bundle: TrainedProviderBundle):
        self.bundle = bundle

    def score(self, request: ComparisonRequest) -> ProviderResult:
        validate_request(request)
        started = perf_counter_ns()
        task = TASKS.index(request.task_id)
        variable = self.bundle.variable_action_mask[task]
        candidates = self.bundle._normalized_candidates(request).numpy()
        previous = np.zeros(8, dtype=np.float64)
        previous[variable] = (request.previous_action[variable] - self.bundle.action_center[task, variable]) / self.bundle.action_half_range[task, variable]
        return _finish(self.provider_id, -np.sum((candidates - previous) ** 2, axis=1), started, model_calls=0, fallback=True)


__all__ = ["TrainedProviderBundle"]
