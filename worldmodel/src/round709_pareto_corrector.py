from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .round688_residual_dynamics import normalize_actor_quaternions, task_utility
from .round702_multistep_corrector import Round702MultistepCorrector


class Round709ParetoCorrector:
    def __init__(self, root: Path):
        self.root = Path(root)
        result_path = self.root / "build-round709-taskwise-pareto-safe-correction/calibration-result.json"
        verification_path = self.root / "build-round709-taskwise-pareto-safe-correction/calibration-verification.json"
        self.result = json.loads(result_path.read_text())
        verification = json.loads(verification_path.read_text())
        if verification.get("status") != "passed" or not verification.get("new_evaluation_authorized"):
            raise ValueError("Round709 calibration is not verified")
        self.correction = Round702MultistepCorrector(root)
        self.strengths = {row["task_index"]: (row["nonquaternion_strength"], row["quaternion_strength"]) for row in self.result["selections"]}
        self.artifact_id = self.result["result_id"]

    def correct(self, state, node_mask, edge, action_first, action_second, goal, task_index, recursive_terminal):
        members, _ = self.correction.correct(state, node_mask, edge, action_first, action_second, goal, task_index, recursive_terminal)
        corrected = members.mean(0)
        recursive = np.asarray(recursive_terminal, dtype=np.float32)
        nonquat, quat = self.strengths[int(task_index)]
        weights = np.full((1, 1, 31), nonquat, dtype=np.float32)
        weights[:, :, 3:7] = quat
        fused = recursive[None] + weights * (corrected[None] - recursive[None])
        fused = normalize_actor_quaternions(torch.from_numpy(fused)).numpy()[0]
        states = np.repeat(fused[None], 3, axis=0)
        current = np.repeat(np.asarray(state, dtype=np.float32)[None], 3, axis=0)
        geometry = np.repeat(np.asarray(goal, dtype=np.float32)[None], 3, axis=0)
        tasks = np.full(3, int(task_index), dtype=np.int64)
        utilities = task_utility(torch.from_numpy(states), torch.from_numpy(current), torch.from_numpy(geometry), torch.from_numpy(tasks)).numpy()
        return states, utilities


__all__ = ["Round709ParetoCorrector"]
