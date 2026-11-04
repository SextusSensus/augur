"""Verified frozen-dynamics plus shared-value-head scorer for live decisions."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .round678_comparison_providers import ComparisonRequest, TASKS
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round678_task_utility import prospective_task_utility
from .round680_decision_head import SharedDecisionValueHead, sha256


class Round680IntegratedScorerError(ValueError):
    pass


class IntegratedDecisionScorer:
    def __init__(self, root: Path):
        self.root = Path(root)
        feature_dir = self.root / "data/round680-decision-head-training"
        training_dir = self.root / "build-round680-decision-head-training"
        evaluation_dir = self.root / "build-round680-decision-head-evaluation"
        feature_manifest = json.loads((feature_dir / "manifest.json").read_text(encoding="utf-8"))
        feature_verification = json.loads((feature_dir / "verification.json").read_text(encoding="utf-8"))
        training = json.loads((training_dir / "training-result.json").read_text(encoding="utf-8"))
        training_verification = json.loads((training_dir / "training-verification.json").read_text(encoding="utf-8"))
        calibration = json.loads((evaluation_dir / "calibration.json").read_text(encoding="utf-8"))
        evaluation = json.loads((evaluation_dir / "development-test-result.json").read_text(encoding="utf-8"))
        evaluation_verification = json.loads((evaluation_dir / "development-test-verification.json").read_text(encoding="utf-8"))
        tensor_path = feature_dir / "decision-head-features.npz"
        if feature_verification.get("status") != "passed" or training_verification.get("status") != "passed" or evaluation.get("status") != "accepted" or evaluation_verification.get("status") != "passed":
            raise Round680IntegratedScorerError("integrated scorer prerequisite verification differs")
        if feature_manifest.get("tensor_sha256") != sha256(tensor_path) or calibration.get("training_result_id") != training.get("result_id"):
            raise Round680IntegratedScorerError("integrated scorer artifact binding differs")
        with np.load(tensor_path, allow_pickle=False) as source:
            self.feature_mean = source["feature_mean"].astype(np.float64)
            self.feature_scale = source["feature_scale"].astype(np.float64)
        self.dynamics = FrozenRound676EnsembleAdapter(self.root)
        self.heads, self.utility_means, self.utility_scales = [], [], []
        for row in training["runs"]:
            checkpoint = torch.load(self.root / row["checkpoint_path"], map_location="cpu", weights_only=False)
            model = SharedDecisionValueHead(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            self.heads.append(model); self.utility_means.append(checkpoint["utility_mean"].numpy()); self.utility_scales.append(checkpoint["utility_scale"].numpy())
        self.temperature = float(calibration["ensemble_standard_deviation_temperature"])
        self.robust_penalty = float(calibration["robust_penalty"])
        self.artifact_id = evaluation["result_id"]

    def _features(self, request: ComparisonRequest, successors: np.ndarray, member_utilities: np.ndarray) -> np.ndarray:
        successor_mean = successors.mean(axis=0); successor_std = successors.std(axis=0)
        utility_mean = member_utilities.mean(axis=0); utility_std = member_utilities.std(axis=0)
        task_one_hot = np.eye(3, dtype=np.float32)[TASKS.index(request.task_id)]
        rows = []
        for candidate in range(8):
            rows.append(np.concatenate([
                request.state.reshape(-1), request.edge_features.reshape(-1), request.previous_action,
                request.candidate_actions[candidate], request.task_geometry, request.task_geometry_mask.astype(np.float32),
                task_one_hot, successor_mean[candidate].reshape(-1), successor_std[candidate].reshape(-1),
                np.asarray([utility_mean[candidate], utility_std[candidate]], dtype=np.float32),
            ]))
        raw = np.asarray(rows, dtype=np.float64)
        normalized = ((raw - self.feature_mean) / self.feature_scale).astype(np.float32)
        if normalized.shape != (8, 477) or not np.isfinite(normalized).all(): raise Round680IntegratedScorerError("live feature tensor differs")
        return normalized

    def score(self, request: ComparisonRequest) -> dict:
        candidate_successors = []
        for candidate in range(8):
            action = request.candidate_actions[candidate]
            isolated = ComparisonRequest(
                request.state, request.node_feature_mask, request.edge_index, request.edge_features,
                request.task_id, request.embodiment_id, request.previous_action,
                np.repeat(action[None, :], 8, axis=0), request.task_geometry, request.task_geometry_mask,
            )
            candidate_successors.append(self.dynamics.predict_members(isolated)[:, 0])
        successors = np.stack(candidate_successors, axis=1)
        dynamics_utilities = prospective_task_utility(successors, request)
        features = torch.from_numpy(self._features(request, successors, dynamics_utilities))
        task = TASKS.index(request.task_id)
        values = []
        with torch.inference_mode():
            for model, means, scales in zip(self.heads, self.utility_means, self.utility_scales):
                # Candidate-wise evaluation removes BLAS batch-order accumulation
                # differences and makes the physical action exactly permutation-equivariant.
                normalized = np.asarray([float(model(features[index:index + 1]).item()) for index in range(8)], dtype=np.float64)
                values.append(normalized * scales[task] + means[task])
        member_scores = np.asarray(values, dtype=np.float64)
        mean = member_scores.mean(axis=0); uncertainty = self.temperature * member_scores.std(axis=0)
        scores = mean - self.robust_penalty * uncertainty
        selected = int(np.argmax(scores))
        return {"selected_index": selected, "scores": scores, "mean_scores": mean, "uncertainty": uncertainty, "predicted_successor": successors.mean(axis=0)[selected], "member_scores": member_scores}


__all__ = ["IntegratedDecisionScorer", "Round680IntegratedScorerError"]
