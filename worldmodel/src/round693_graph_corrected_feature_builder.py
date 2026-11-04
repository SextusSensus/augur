from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .round688_residual_dynamics import normalize_actor_quaternions, task_utility
from .round693_graph_dynamics import GraphResidualDynamics


class Round693GraphCorrectedFeatureBuilder:
    """Apply the frozen Round693 graph residual ensemble to one 8-action feature set."""

    def __init__(self, root: Path):
        self.root = Path(root)
        result = json.loads((self.root / "build-round693-graph-dynamics-training/training-result.json").read_text())
        verification = json.loads((self.root / "build-round693-graph-dynamics-training/training-verification.json").read_text())
        if verification.get("status") != "passed" or result.get("evaluation_access_count") != 0:
            raise ValueError("Round693 graph dynamics training evidence differs")
        self.members = []
        for row in result["runs"]:
            checkpoint = torch.load(self.root / row["checkpoint_path"], map_location="cpu", weights_only=False)
            model = GraphResidualDynamics()
            model.load_state_dict(checkpoint["model_state_dict"], strict=True)
            model.eval()
            self.members.append((model, checkpoint))
        self.artifact_id = result["result_id"]

    @staticmethod
    def _components(raw_set: np.ndarray, node_mask: np.ndarray):
        raw = np.asarray(raw_set, dtype=np.float32)
        mask = np.asarray(node_mask, dtype=np.float32)
        if raw.shape != (8, 477) or mask.shape != (4, 31):
            raise ValueError("Round693 graph input shape differs")
        state = np.repeat(raw[0, :124].reshape(1, 4, 31), 8, axis=0)
        masks = np.broadcast_to(mask[None, :, :], state.shape).copy()
        edge = np.repeat(raw[0, 124:196].reshape(1, 12, 6), 8, axis=0)
        action = raw[:, 204:212]
        goal = np.repeat(raw[0, 212:218][None, :], 8, axis=0)
        task_one = np.repeat(raw[0, 224:227][None, :], 8, axis=0)
        frozen = raw[:, 227:351].reshape(8, 4, 31)
        task_index = int(np.argmax(raw[0, 224:227]))
        tasks = np.full(8, task_index, dtype=np.int64)
        return raw, state, masks, edge, action, goal, task_one, frozen, tasks

    def transform(self, raw_set: np.ndarray, node_mask: np.ndarray):
        raw, state, masks, edge, action, goal, task_one, frozen, tasks = self._components(raw_set, node_mask)
        member_states, member_utilities = [], []
        with torch.inference_mode():
            for model, checkpoint in self.members:
                ns = torch.from_numpy(((state - checkpoint["state_mean"].numpy()) / checkpoint["state_scale"].numpy()).astype(np.float32))
                ed = torch.from_numpy(((edge - checkpoint["edge_mean"].numpy()) / checkpoint["edge_scale"].numpy()).astype(np.float32))
                ac = torch.from_numpy(((action - checkpoint["action_mean"].numpy()) / checkpoint["action_scale"].numpy()).astype(np.float32))
                go = torch.from_numpy(((goal - checkpoint["goal_mean"].numpy()) / checkpoint["goal_scale"].numpy()).astype(np.float32))
                z = model(ns, torch.from_numpy(masks), ed, ac, go, torch.from_numpy(task_one))
                corrected = normalize_actor_quaternions(
                    torch.from_numpy(frozen)
                    + z * checkpoint["residual_scale"].to(torch.float32)
                    + checkpoint["residual_mean"].to(torch.float32)
                )
                utilities = task_utility(
                    corrected,
                    torch.from_numpy(state),
                    torch.from_numpy(goal),
                    torch.from_numpy(tasks),
                )
                member_states.append(corrected.numpy())
                member_utilities.append(utilities.numpy())
        states = np.asarray(member_states, dtype=np.float32)
        utilities = np.asarray(member_utilities, dtype=np.float32)
        result = raw.copy()
        result[:, 227:351] = states.mean(0).reshape(8, 124)
        result[:, 351:475] = states.std(0).reshape(8, 124)
        result[:, 475] = utilities.mean(0)
        result[:, 476] = utilities.std(0)
        return result, states, utilities


__all__ = ["Round693GraphCorrectedFeatureBuilder"]
