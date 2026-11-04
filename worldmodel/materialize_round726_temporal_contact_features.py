from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_head import canonical_id, sha256


def build_temporal_features(root: Path, data: dict[str, np.ndarray]) -> np.ndarray:
    current = new_raw_features(root, data)[:, :, :227]
    temporal = np.empty((len(current), 8, 424), dtype=np.float32)
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(len(current))}
    for i in range(len(current)):
        step = int(data["step_index"][i])
        previous = lookup.get((int(data["episode_seed"][i]), step - 1))
        if step == 0:
            state_delta = np.zeros(124, dtype=np.float32)
            edge_delta = np.zeros(72, dtype=np.float32)
            initial = 1.0
        elif previous is None:
            raise ValueError("noninitial trajectory row has no preceding state")
        else:
            state_delta = (data["state"][i] - data["state"][previous]).reshape(-1).astype(np.float32)
            edge_delta = (data["edge_features"][i] - data["edge_features"][previous]).reshape(-1).astype(np.float32)
            initial = 0.0
        history = np.concatenate([state_delta, edge_delta, np.asarray([initial], dtype=np.float32)])
        temporal[i] = np.concatenate([current[i], np.broadcast_to(history, (8, 197))], axis=1)
    return temporal


def main() -> None:
    root = Path(__file__).resolve().parent
    source_dir = root / "data/round725-multidomain-contact-corpus"
    manifest = json.loads((source_dir / "manifest.json").read_text())
    verification = json.loads((source_dir / "verification.json").read_text())
    source_path = source_dir / "counterfactuals.npz"
    if verification.get("status") != "passed" or manifest.get("tensor_sha256") != sha256(source_path):
        raise SystemExit("Round725 source corpus is not verified")
    with np.load(source_path, allow_pickle=False) as source:
        data = {key: source[key].copy() for key in source.files}
    full_current = new_raw_features(root, data)
    features = build_temporal_features(root, data)
    if features.shape != (576, 8, 424) or not np.isfinite(features).all():
        raise SystemExit("Round726 feature inventory differs")
    output = root / "data/round726-temporal-contact-features"
    output.mkdir(parents=True, exist_ok=True)
    tensor_path = output / "features.npz"
    np.savez_compressed(tensor_path, features=features, analytic_base_score=full_current[:, :, 475].astype(np.float32),
        utility_target=data["candidate_utilities"].astype(np.float32),
        domain_id=data["domain_id"].astype(np.int64), episode_seed=data["episode_seed"].astype(np.int64),
        step_index=data["step_index"].astype(np.int64), role=data["role"])
    result = {
        "schema": "worldmodel.round726.temporal-contact-features.v1", "round": 726,
        "status": "features_complete_pending_independent_verification", "state_count": 576,
        "candidate_count": 8, "feature_width": 424, "current_observed_width": 227,
        "temporal_history_width": 197, "initial_state_count": int(np.sum(data["step_index"] == 0)),
        "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"],
        "preregistration_sha256": sha256(root / "specs/round726_temporal_contact_generalization_preregistration.json"),
        "label_fields_used_as_features": [], "predicted_successor_features_used": False,
        "frozen_analytic_base_score_used_outside_neural_input": True,
        "round684_seeds_opened": False, "hardware_dispatch_count": 0
    }
    result["tensor_sha256"] = sha256(tensor_path)
    result["manifest_id"] = canonical_id(result)
    (output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
