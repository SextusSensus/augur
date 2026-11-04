from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_features import FEATURE_GROUPS, canonical_id, materialize, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    source_dir = root / "data/round680-counterfactual-development"
    output_dir = root / "data/round680-decision-head-training"
    manifest_path = output_dir / "manifest.json"
    tensor_path = output_dir / "decision-head-features.npz"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    unsigned = {key: value for key, value in manifest.items() if key != "manifest_id"}
    with np.load(tensor_path, allow_pickle=False) as source:
        arrays = {key: source[key].copy() for key in source.files}
    rebuilt, rebuilt_manifest = materialize(root, source_dir)
    train = arrays["role"] == "train"
    train_rows = arrays["raw_features"][train].reshape(-1, 477).astype(np.float64)
    mean = train_rows.mean(axis=0)
    scale = train_rows.std(axis=0)
    constant = scale < 1e-8
    scale[constant] = 1.0
    normalized = ((arrays["raw_features"].astype(np.float64) - mean) / scale).astype(np.float32)
    checks = {
        "schema_round_status": manifest.get("schema") == "worldmodel.round680.integrated-decision-head-features.v1" and manifest.get("round") == 680 and manifest.get("status") == "features_materialized_without_training",
        "manifest_identity": manifest.get("manifest_id") == canonical_id(unsigned),
        "tensor_hash": manifest.get("tensor_sha256") == sha256(tensor_path),
        "source_manifest_bound": manifest.get("source_manifest_id") == "369d1099af7956b2f167afdf904e7b8c8e0ca02b6e46f7c42911c85fb5228ea6",
        "source_tensor_bound": manifest.get("source_tensor_sha256") == "46ea185b9b183bedbdb19207808e73a191d1b34546a95b52e3058019fa4712a2",
        "source_verification_bound": manifest.get("source_verification_evidence_id") == "041c923e609178b8a319a42a525cc09903f27af0b5e793ce2fd3cb722e935002",
        "feature_shape": arrays["raw_features"].shape == (384, 8, 477) and arrays["normalized_features"].shape == (384, 8, 477),
        "target_shapes": arrays["utility_target"].shape == arrays["success_target"].shape == arrays["reward_target"].shape == (384, 8),
        "all_floats_finite": all(np.isfinite(value).all() for value in arrays.values() if np.issubdtype(value.dtype, np.floating)),
        "feature_groups_exact": manifest.get("feature_groups") == FEATURE_GROUPS and sum(FEATURE_GROUPS.values()) == 477,
        "label_fields_explicitly_forbidden": set(manifest.get("label_fields_forbidden_from_features", [])) == {"candidate_utilities", "candidate_rewards", "candidate_successes", "candidate_successor_states"},
        "train_role_only_normalization": int(train.sum()) == 288 and manifest.get("normalization_fit_candidate_rows") == 2304 and manifest.get("normalization_fit_role") == "train_only",
        "normalization_mean_recomputed": float(np.max(np.abs(mean - arrays["feature_mean"]))) <= 2e-6,
        "normalization_scale_recomputed": float(np.max(np.abs(scale - arrays["feature_scale"]))) <= 2e-6,
        "constant_mask_recomputed": np.array_equal(constant, arrays["constant_feature_mask"]),
        "normalized_features_recomputed": float(np.max(np.abs(normalized - arrays["normalized_features"]))) == 0.0,
        "independent_feature_rebuild_exact": all(np.array_equal(arrays[key], rebuilt[key]) for key in rebuilt),
        "rebuilt_contract_stable": all(rebuilt_manifest.get(key) == manifest.get(key) for key in ("state_count", "candidate_count", "feature_width", "feature_groups", "feature_slices", "normalization_fit_role", "normalization_fit_candidate_rows")),
        "roles_whole_and_disjoint": {role: int(np.sum(arrays["role"] == role)) for role in ("train", "calibration", "development_test")} == {"train": 288, "calibration": 48, "development_test": 48},
        "no_training_fresh_or_hardware": manifest.get("training_executed") is False and manifest.get("fresh_g4_roles_opened") is False and manifest.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {
        "schema": "worldmodel.round680.integrated-decision-feature-verification.v1",
        "round": 680,
        "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "manifest_id": manifest.get("manifest_id"),
        "tensor_sha256": manifest.get("tensor_sha256"),
        "claim_boundary": "verified pre-outcome features only; no training or decision capability claim",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    (output_dir / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("status", "checks_passed", "checks_total", "evidence_id")}, indent=2))
    if evidence["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
