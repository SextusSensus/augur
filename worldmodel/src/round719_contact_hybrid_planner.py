from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round680_decision_head import canonical_id, sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner
from .round719_contact_residual_ranker import ContactResidualSetRanker


class Round719ContactHybridPlanner(Round696ArbitratedPlanner):
    def __init__(self, root: Path):
        super().__init__(root)
        self.round696_artifact_id = self.artifact_id
        training_dir = self.root / "build-round719-contact-residual-training"
        result = json.loads((training_dir / "training-result.json").read_text())
        verification = json.loads((training_dir / "training-verification.json").read_text())
        if verification.get("status") != "passed" or not verification.get("round719_development_authorized"):
            raise ValueError("Round719 contact expert is not authorized")
        self.contact_models = []
        self.contact_stats = []
        for row in result["runs"]:
            checkpoint = torch.load(self.root / row["checkpoint_path"], map_location="cpu", weights_only=False)
            model = ContactResidualSetRanker(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            self.contact_models.append(model)
            self.contact_stats.append(checkpoint)
        self.training_result_id = result["result_id"]
        self.preregistration_sha256 = sha256(self.root / "specs/round719_contact_residual_ranker_preregistration.json")
        self.artifact_id = canonical_id({"schema":"worldmodel.round719.contact-hybrid-planner.v1","round696_artifact_id":self.round696_artifact_id,"training_result_id":self.training_result_id,"preregistration_sha256":self.preregistration_sha256})

    def score(self, request):
        result = super().score(request)
        physical_members = np.asarray(result["member_scores"], dtype=np.float64)
        if request.task_id in {"PickCube-v1", "PushCube-v1"}:
            scores = np.median(physical_members, axis=0)
            result["interaction_regime"] = "smooth_member_median"
            result["contact_residual_members"] = np.zeros_like(physical_members)
        else:
            observed = np.asarray(result["raw_features"], dtype=np.float64)[:, :227]
            residual_members = []
            with torch.inference_mode():
                for model, checkpoint in zip(self.contact_models, self.contact_stats):
                    normalized = ((observed - checkpoint["feature_mean"].numpy()) / checkpoint["feature_scale"].numpy()).astype(np.float32)
                    normalized_residual = model.forward_exact(torch.from_numpy(normalized)[None]).numpy()
                    residual_members.append(normalized_residual * float(checkpoint["residual_scale"]) + float(checkpoint["residual_mean"]))
            residual_members = np.asarray(residual_members, dtype=np.float64)
            scores = physical_members.mean(0) + np.median(residual_members, axis=0)
            result["interaction_regime"] = "contact_residual_expert"
            result["contact_residual_members"] = residual_members
        result["selected_index"] = int(np.argmax(scores))
        result["scores"] = scores
        result["mean_scores"] = scores.copy()
        result["uncertainty"] = np.median(np.abs(physical_members - np.median(physical_members, axis=0)[None]), axis=0)
        return result


__all__ = ["Round719ContactHybridPlanner"]

