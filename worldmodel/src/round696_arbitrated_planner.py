from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .round678_comparison_providers import ComparisonRequest, TASKS
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round678_task_utility import prospective_task_utility
from .round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder


class Round696ArbitratedPlanner:
    def __init__(self, root: Path):
        self.root = Path(root)
        evaluation = json.loads((self.root / "data/round695-physics-arbitration-evaluation/evaluation-result.json").read_text())
        verification = json.loads((self.root / "data/round695-physics-arbitration-evaluation/evaluation-verification.json").read_text())
        if evaluation.get("status") != "accepted_for_round696_closed_loop" or not verification.get("round696_closed_loop_authorized"):
            raise ValueError("Round696 integration is not authorized")
        self.dynamics = FrozenRound676EnsembleAdapter(self.root)
        self.builder = Round695ArbitratedFeatureBuilder(self.root)
        self.artifact_id = self.builder.artifact_id

    def score(self, request: ComparisonRequest) -> dict:
        branches = []
        for candidate in range(8):
            action = request.candidate_actions[candidate]
            isolated = ComparisonRequest(request.state, request.node_feature_mask, request.edge_index, request.edge_features, request.task_id, request.embodiment_id, request.previous_action, np.repeat(action[None, :], 8, axis=0), request.task_geometry, request.task_geometry_mask)
            branches.append(self.dynamics.predict_members(isolated)[:, 0])
        successors = np.stack(branches, axis=1); utility = prospective_task_utility(successors, request)
        successor_mean, successor_std = successors.mean(0), successors.std(0); utility_mean, utility_std = utility.mean(0), utility.std(0); one_hot = np.eye(3, dtype=np.float32)[TASKS.index(request.task_id)]
        raw = np.asarray([np.concatenate([request.state.reshape(-1), request.edge_features.reshape(-1), request.previous_action, request.candidate_actions[candidate], request.task_geometry, request.task_geometry_mask.astype(np.float32), one_hot, successor_mean[candidate].reshape(-1), successor_std[candidate].reshape(-1), np.asarray([utility_mean[candidate], utility_std[candidate]], dtype=np.float32)]) for candidate in range(8)], dtype=np.float32)
        # The arbitrator is candidate-local. Evaluate every candidate in an
        # identical replicated batch so BLAS row ordering cannot influence its
        # score when the caller permutes the candidate set.
        state_columns, utility_columns, weight_columns = [], [], []
        for candidate in range(8):
            isolated_raw = np.repeat(raw[candidate:candidate + 1], 8, axis=0)
            _, candidate_states, candidate_utilities, candidate_weights = self.builder.transform(isolated_raw, request.node_feature_mask)
            state_columns.append(candidate_states[:, 0]); utility_columns.append(candidate_utilities[:, 0]); weight_columns.append(candidate_weights[:, 0])
        corrected_states = np.stack(state_columns, axis=1); corrected_utilities = np.stack(utility_columns, axis=1); graph_weights = np.stack(weight_columns, axis=1)
        scores = corrected_utilities.mean(0).astype(np.float64); uncertainty = corrected_utilities.std(0).astype(np.float64); selected = int(np.argmax(scores))
        mean_successors = corrected_states.mean(0)
        return {"selected_index": selected, "scores": scores, "mean_scores": scores.copy(), "uncertainty": uncertainty, "predicted_successor": mean_successors[selected], "candidate_predicted_successors": mean_successors, "member_scores": corrected_utilities.astype(np.float64), "mean_graph_weight": graph_weights.mean(0).mean(1).astype(np.float64), "raw_features": raw}


__all__ = ["Round696ArbitratedPlanner"]
