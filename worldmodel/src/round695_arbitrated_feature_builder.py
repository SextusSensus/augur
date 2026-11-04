from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .round688_residual_dynamics import normalize_actor_quaternions, task_utility
from .round691_corrected_feature_builder import Round691CorrectedFeatureBuilder
from .round693_graph_corrected_feature_builder import Round693GraphCorrectedFeatureBuilder
from .round695_physics_arbitrator import PhysicsArbitrator, arbitration_features, fuse_successors


class Round695ArbitratedFeatureBuilder:
    """One deployable structured-state model system combining flat and relational dynamics."""

    def __init__(self, root: Path):
        self.root = Path(root)
        result = json.loads((self.root / "build-round695-physics-arbitration-training/training-result.json").read_text())
        verification = json.loads((self.root / "build-round695-physics-arbitration-training/training-verification.json").read_text())
        if verification.get("status") != "passed" or not verification.get("new_evaluation_collection_authorized"):
            raise ValueError("Round695 arbitration training is not verified")
        self.flat = Round691CorrectedFeatureBuilder(self.root)
        self.graph = Round693GraphCorrectedFeatureBuilder(self.root)
        self.members = []
        for row in result["arbitrator_runs"]:
            checkpoint = torch.load(self.root / row["checkpoint_path"], map_location="cpu", weights_only=False)
            model = PhysicsArbitrator(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            self.members.append((model, checkpoint["feature_mean"].numpy(), checkpoint["feature_scale"].numpy()))
        self.artifact_id = result["result_id"]

    def transform(self, raw_set: np.ndarray, node_mask: np.ndarray, return_components: bool = False):
        raw = np.asarray(raw_set, dtype=np.float32)
        mask = np.asarray(node_mask, dtype=np.float32)
        if raw.shape != (8, 477) or mask.shape != (4, 31):
            raise ValueError("Round695 arbitration input differs")
        _, flat_members, flat_utilities = self.flat.transform(raw)
        _, graph_members, graph_utilities = self.graph.transform(raw, mask)
        flat = flat_members.mean(0); graph = graph_members.mean(0)
        flat_utility = flat_utilities.mean(0); graph_utility = graph_utilities.mean(0)
        current = np.repeat(raw[0, :124].reshape(1, 4, 31), 8, axis=0)
        masks = np.broadcast_to(mask[None, :, :], current.shape).copy()
        action = raw[:, 204:212]
        goal = np.repeat(raw[0, 212:218][None, :], 8, axis=0)
        goal_mask = np.repeat(raw[0, 218:224][None, :], 8, axis=0)
        task_one = np.repeat(raw[0, 224:227][None, :], 8, axis=0)
        tasks = np.full(8, int(np.argmax(raw[0, 224:227])), dtype=np.int64)
        with torch.inference_mode():
            features = arbitration_features(
                torch.from_numpy(task_one), torch.from_numpy(action), torch.from_numpy(goal), torch.from_numpy(goal_mask),
                torch.from_numpy(flat_utility), torch.from_numpy(graph_utility), torch.from_numpy(current),
                torch.from_numpy(masks), torch.from_numpy(flat), torch.from_numpy(graph),
            ).numpy()
            states, utilities, weights = [], [], []
            for model, mean, scale in self.members:
                alpha = model(torch.from_numpy(((features - mean) / scale).astype(np.float32)))
                fused = normalize_actor_quaternions(fuse_successors(torch.from_numpy(flat), torch.from_numpy(graph), alpha))
                utility = task_utility(fused, torch.from_numpy(current), torch.from_numpy(goal), torch.from_numpy(tasks))
                states.append(fused.numpy()); utilities.append(utility.numpy()); weights.append(alpha.numpy())
        states = np.asarray(states, dtype=np.float32); utilities = np.asarray(utilities, dtype=np.float32); weights = np.asarray(weights, dtype=np.float32)
        result = raw.copy(); result[:, 227:351] = states.mean(0).reshape(8, 124); result[:, 351:475] = states.std(0).reshape(8, 124); result[:, 475] = utilities.mean(0); result[:, 476] = utilities.std(0)
        if return_components:
            return result, states, utilities, weights, flat_members, flat_utilities, graph_members, graph_utilities
        return result, states, utilities, weights


__all__ = ["Round695ArbitratedFeatureBuilder"]
