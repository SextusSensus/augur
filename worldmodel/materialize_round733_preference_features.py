from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from calibrate_round729_analytic_fallback import load, utility
from select_round732_latent_mode_rule import predictions
from src.round680_decision_head import canonical_id, sha256


def raw_features(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> np.ndarray:
    utilities, probabilities = predictions(root, data, runs); utility_features = utilities.transpose(1, 2, 0, 3).reshape(len(data["history"]), 8, 9); probability_features = probabilities.transpose(1, 2, 0, 3).reshape(len(data["history"]), 8, 9)
    analytic = utility(data["base_successor"], data)[..., None]; return np.concatenate([utility_features, probability_features, analytic, data["query"][:, :, :8]], axis=-1).astype(np.float32)


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; directory = root / "data/round729-role-separated-dynamics-tensors"; output = root / "data/round733-preference-features"; output.mkdir(parents=True, exist_ok=True)
    training = json.loads((source_build / "training-result.json").read_text()); capacity = json.loads((source_build / "capacity-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    if capacity.get("status") != "passed": raise SystemExit("Round731 capacity is not verified")
    role_data = {role: load(directory / f"{role}.npz") for role in ("fit", "selection", "calibration")}; raw = {role: raw_features(root, data, training["runs"]) for role, data in role_data.items()}; fit_rows = raw["fit"].reshape(-1, 27).astype(np.float64); mean = fit_rows.mean(0); scale = fit_rows.std(0); scale[scale < 1e-8] = 1; artifacts = {}
    for role in ("fit", "selection", "calibration"):
        path = output / f"{role}.npz"; np.savez_compressed(path, raw_features=raw[role], normalized_features=((raw[role] - mean) / scale).astype(np.float32), utility_target=role_data[role]["candidate_utilities"].astype(np.float32), feature_mean=mean, feature_scale=scale, seed_block=role_data[role]["seed_block"], original_index=role_data[role]["original_index"])
        artifacts[role] = {"file": path.name, "sha256": sha256(path), "state_count": len(raw[role])}
    result = {"schema": "worldmodel.round733.preference-features.v1", "round": 733, "status": "complete_pending_independent_verification", "round731_training_result_id": training["result_id"], "round731_capacity_verification_evidence_id": capacity["evidence_id"], "source_tensor_manifest_id": manifest["manifest_id"],
        "feature_width": 27, "candidate_count": 8, "artifacts": artifacts, "normalization_fit_role": "fit_only", "preregistration_sha256": sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"), "label_fields_in_features": [], "accessed_source_roles": ["fit", "selection", "calibration"],
        "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["manifest_id"] = canonical_id(result); (output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
