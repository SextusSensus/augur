from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round731_multimodal_hybrid_dynamics import MultimodalHybridContactDynamics


def role_tensors(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> dict[str, np.ndarray]:
    successors, utilities, probabilities, scales = [], [], [], []
    for run in runs:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = MultimodalHybridContactDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): residuals, logits = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)); probability = torch.softmax(logits, dim=-1).numpy()
        member_successors = data["base_successor"][:, :, None] + residuals.numpy() * checkpoint["residual_scale"].numpy(); member_utilities = np.stack([utility(member_successors[:, :, mode], data) for mode in range(3)], axis=-1); successors.append(member_successors); utilities.append(member_utilities); probabilities.append(probability); scales.append(checkpoint["residual_scale"].numpy())
    row = np.arange(len(data["history"])); final_history_step = data["history_length"] - 1
    return {"mode_successors": np.asarray(successors, dtype=np.float32), "mode_utilities": np.asarray(utilities, dtype=np.float32), "mode_probabilities": np.asarray(probabilities, dtype=np.float32), "member_residual_scale": np.asarray(scales),
        "current_state": data["current_state"].astype(np.float32), "current_state_mask": data["target_mask"][:, 0].astype(np.bool_), "previous_action": data["history"][row, final_history_step, 196:204].astype(np.float32), "candidate_actions": data["query"][:, :, :8].astype(np.float32), "utility_target": data["candidate_utilities"].astype(np.float32), "episode_seed": data["episode_seed"], "step_index": data["step_index"], "seed_block": data["seed_block"]}


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; source_dir = root / "data/round729-role-separated-dynamics-tensors"; output = root / "data/round734-latent-rollout-tensors"; output.mkdir(parents=True, exist_ok=True); training = json.loads((source_build / "training-result.json").read_text()); capacity = json.loads((source_build / "capacity-verification.json").read_text()); source_manifest = json.loads((source_dir / "manifest.json").read_text())
    if capacity.get("status") != "passed": raise SystemExit("Round731 capacity is not verified")
    artifacts = {}
    for role in ("selection", "calibration"):
        source_path = source_dir / f"{role}.npz"
        if sha256(source_path) != source_manifest["artifacts"][role]["sha256"]: raise SystemExit(f"Round734 {role} source differs")
        arrays = role_tensors(root, load(source_path), training["runs"]); path = output / f"{role}.npz"; np.savez_compressed(path, **arrays); artifacts[role] = {"file": path.name, "sha256": sha256(path), "state_count": len(arrays["current_state"])}
    manifest = {"schema": "worldmodel.round734.latent-rollout-tensors.v1", "round": 734, "status": "complete_pending_independent_verification", "round731_training_result_id": training["result_id"], "round731_capacity_verification_evidence_id": capacity["evidence_id"], "source_tensor_manifest_id": source_manifest["manifest_id"], "member_count": 3, "mode_count": 3, "candidate_count": 8, "state_width": 124, "artifacts": artifacts,
        "preregistration_sha256": sha256(root / "specs/round734_bayesian_contact_mode_filter_preregistration.json"), "roles_accessed": ["selection", "calibration"], "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; manifest["manifest_id"] = canonical_id(manifest); (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n"); print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
