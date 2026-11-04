from __future__ import annotations

from pathlib import Path
import numpy as np

from .round680_decision_head import canonical_id, sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner


class Round698MinimaxPlanner(Round696ArbitratedPlanner):
    def __init__(self, root: Path):
        super().__init__(root)
        self.base_model_artifact_id = self.artifact_id
        self.preregistration_sha256 = sha256(self.root / "specs/round698_cross_model_minimax_preregistration.json")
        self.artifact_id = canonical_id({"schema": "worldmodel.round698.cross-model-minimax-planner.v1", "base_model_artifact_id": self.base_model_artifact_id, "preregistration_sha256": self.preregistration_sha256})

    def score(self, request):
        # Rebuild the same candidate-local inputs as the parent, while retaining
        # each structural model's utility for coefficient-free robust selection.
        branches = []
        for candidate in range(8):
            action = request.candidate_actions[candidate]
            from .round678_comparison_providers import ComparisonRequest
            isolated = ComparisonRequest(request.state, request.node_feature_mask, request.edge_index, request.edge_features, request.task_id, request.embodiment_id, request.previous_action, np.repeat(action[None, :], 8, axis=0), request.task_geometry, request.task_geometry_mask)
            branches.append(self.dynamics.predict_members(isolated)[:, 0])
        from .round678_task_utility import prospective_task_utility
        from .round678_comparison_providers import TASKS
        successors = np.stack(branches, axis=1); utility = prospective_task_utility(successors, request); successor_mean, successor_std = successors.mean(0), successors.std(0); utility_mean, utility_std = utility.mean(0), utility.std(0); one_hot = np.eye(3, dtype=np.float32)[TASKS.index(request.task_id)]
        raw = np.asarray([np.concatenate([request.state.reshape(-1), request.edge_features.reshape(-1), request.previous_action, request.candidate_actions[candidate], request.task_geometry, request.task_geometry_mask.astype(np.float32), one_hot, successor_mean[candidate].reshape(-1), successor_std[candidate].reshape(-1), np.asarray([utility_mean[candidate], utility_std[candidate]], dtype=np.float32)]) for candidate in range(8)], dtype=np.float32)
        state_columns, arbitrated_columns, flat_columns, graph_columns = [], [], [], []
        for candidate in range(8):
            isolated_raw = np.repeat(raw[candidate:candidate + 1], 8, axis=0)
            _, states, arb_utility, _, _, flat_utility, _, graph_utility = self.builder.transform(isolated_raw, request.node_feature_mask, return_components=True)
            state_columns.append(states[:, 0]); arbitrated_columns.append(arb_utility[:, 0]); flat_columns.append(flat_utility[:, 0]); graph_columns.append(graph_utility[:, 0])
        corrected_states = np.stack(state_columns, axis=1); arbitrated = np.stack(arbitrated_columns, axis=1); flat = np.stack(flat_columns, axis=1); graph = np.stack(graph_columns, axis=1)
        structural_means = np.stack([flat.mean(0), graph.mean(0), arbitrated.mean(0)], axis=0).astype(np.float64); scores = structural_means.min(0); selected = int(np.argmax(scores)); structural_spread = structural_means.max(0) - structural_means.min(0)
        return {"selected_index": selected, "scores": scores, "mean_scores": scores.copy(), "uncertainty": structural_spread, "predicted_successor": corrected_states.mean(0)[selected], "member_scores": structural_means, "flat_scores": structural_means[0], "graph_scores": structural_means[1], "arbitrated_scores": structural_means[2]}


__all__ = ["Round698MinimaxPlanner"]
