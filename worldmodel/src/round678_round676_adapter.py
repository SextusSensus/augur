"""Custody-verified frozen Round 676 ensemble adapter for Round 678."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .round675_evaluator import load_model, load_normalization
from .round675_physics_objective import normalize_inputs, physical_prediction
from .round678_comparison_providers import ComparisonRequest, Round678ProviderError, TASKS


class FrozenRound676EnsembleAdapter:
    member_ids = ("ranked_primary_member_1", "ranked_primary_member_2", "ranked_primary_member_3")

    def __init__(self, root: Path, device: str = "cpu"):
        self.root = Path(root)
        self.device = torch.device(device)
        if self.device.type != "cpu":
            raise Round678ProviderError("Round 678 adapter preflight is CPU-only")
        custody = json.loads((self.root / "build-round676-evaluation/evaluation-custody.json").read_text(encoding="utf-8"))
        architecture = json.loads((self.root / "specs/round675_fresh_model_architecture.json").read_text(encoding="utf-8"))
        if custody.get("round") != 676 or custody.get("gate") != "evaluation_custody":
            raise Round678ProviderError("Round 676 custody differs")
        self.normalization = load_normalization(self.root, custody, self.device)
        self.models = [load_model(self.root, custody, run_id, architecture["configuration"], self.device) for run_id in self.member_ids]
        if any(model.training for model in self.models):
            raise Round678ProviderError("frozen ensemble member is not in evaluation mode")

    def predict_members(self, request: ComparisonRequest) -> np.ndarray:
        state = torch.from_numpy(np.asarray(request.state, dtype=np.float32)).to(self.device).unsqueeze(0).repeat(8, 1, 1)
        edges = torch.from_numpy(np.asarray(request.edge_features, dtype=np.float32)).to(self.device).unsqueeze(0).repeat(8, 1, 1)
        action = torch.from_numpy(np.asarray(request.candidate_actions, dtype=np.float32)).to(self.device)
        edge_index = torch.from_numpy(np.asarray(request.edge_index, dtype=np.int64)).to(self.device)
        task = torch.full((8,), TASKS.index(request.task_id), dtype=torch.long, device=self.device)
        state_n, edge_n, action_n, mask = normalize_inputs(state, edges, action, self.normalization)
        outputs = []
        with torch.inference_mode():
            for model in self.models:
                prediction = model(state_n, mask, edge_index, edge_n, action_n, task)
                successor, _ = physical_prediction(state, prediction["delta_mean"], self.normalization)
                outputs.append(successor.cpu().numpy())
        result = np.asarray(outputs, dtype=np.float32)
        if result.shape != (3, 8, 4, 31) or not np.isfinite(result).all():
            raise Round678ProviderError("Round 676 successor output differs")
        return result

    def predict_rollout_members(self, request: ComparisonRequest, horizon: int = 8) -> np.ndarray:
        """Roll each candidate through each frozen member without observed futures."""
        if not isinstance(horizon, int) or horizon < 1 or horizon > 8:
            raise Round678ProviderError("rollout horizon lies outside the accepted Round 676 range")
        initial = np.asarray(request.state, dtype=np.float32)
        actions = torch.from_numpy(np.asarray(request.candidate_actions, dtype=np.float32)).to(self.device)
        edge_index = torch.from_numpy(np.asarray(request.edge_index, dtype=np.int64)).to(self.device)
        task = torch.full((8,), TASKS.index(request.task_id), dtype=torch.long, device=self.device)
        outputs = []
        with torch.inference_mode():
            for model in self.models:
                state = torch.from_numpy(initial).to(self.device).unsqueeze(0).repeat(8, 1, 1)
                for _ in range(horizon):
                    edges = torch.empty((8, 12, 6), dtype=state.dtype, device=self.device)
                    for edge, (source, target) in enumerate(np.asarray(request.edge_index).T):
                        edges[:, edge, :3] = state[:, source, :3] - state[:, target, :3]
                        edges[:, edge, 3:] = state[:, source, 7:10] - state[:, target, 7:10]
                    state_n, edge_n, action_n, mask = normalize_inputs(state, edges, actions, self.normalization)
                    prediction = model(state_n, mask, edge_index, edge_n, action_n, task)
                    state, _ = physical_prediction(state, prediction["delta_mean"], self.normalization)
                outputs.append(state.cpu().numpy())
        result = np.asarray(outputs, dtype=np.float32)
        if result.shape != (3, 8, 4, 31) or not np.isfinite(result).all():
            raise Round678ProviderError("Round 676 rollout successor output differs")
        return result


__all__ = ["FrozenRound676EnsembleAdapter"]
