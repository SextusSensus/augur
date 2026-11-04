from __future__ import annotations

from pathlib import Path
import numpy as np

from .round680_decision_head import canonical_id, sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner


class Round718MemberMedianPlanner(Round696ArbitratedPlanner):
    """Coefficient-free robust aggregation of one-step physical utilities."""

    def __init__(self, root: Path):
        super().__init__(root)
        self.round696_artifact_id = self.artifact_id
        self.preregistration_sha256 = sha256(
            self.root / "specs/round718_member_median_preregistration.json"
        )
        self.artifact_id = canonical_id({
            "schema": "worldmodel.round718.member-median-planner.v1",
            "round696_artifact_id": self.round696_artifact_id,
            "preregistration_sha256": self.preregistration_sha256,
        })

    def score(self, request):
        result = super().score(request)
        members = np.asarray(result["member_scores"], dtype=np.float64)
        if members.ndim != 2 or members.shape[1] != 8:
            raise ValueError("Round696 member score matrix differs from [members, 8]")
        scores = np.median(members, axis=0)
        result["selected_index"] = int(np.argmax(scores))
        result["scores"] = scores
        result["mean_scores"] = members.mean(axis=0)
        result["uncertainty"] = np.median(np.abs(members - scores[None, :]), axis=0)
        return result


__all__ = ["Round718MemberMedianPlanner"]

