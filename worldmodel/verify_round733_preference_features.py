from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from calibrate_round729_analytic_fallback import load, utility
from select_round732_latent_mode_rule import predictions
from src.round680_decision_head import canonical_id, sha256


def recompute(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> np.ndarray:
    utilities, probabilities = predictions(root, data, runs); return np.concatenate([utilities.transpose(1, 2, 0, 3).reshape(len(data["history"]), 8, 9), probabilities.transpose(1, 2, 0, 3).reshape(len(data["history"]), 8, 9), utility(data["base_successor"], data)[..., None], data["query"][:, :, :8]], axis=-1).astype(np.float32)


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; source_dir = root / "data/round729-role-separated-dynamics-tensors"; output = root / "data/round733-preference-features"; manifest = json.loads((output / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id"); training = json.loads((source_build / "training-result.json").read_text()); capacity = json.loads((source_build / "capacity-verification.json").read_text()); source_manifest = json.loads((source_dir / "manifest.json").read_text()); raw = {}; saved = {}; role_checks = {}
    for role in ("fit", "selection", "calibration"):
        data = load(source_dir / f"{role}.npz"); raw[role] = recompute(root, data, training["runs"])
        with np.load(output / f"{role}.npz", allow_pickle=False) as archive: saved[role] = {key: archive[key].copy() for key in archive.files}
    mean = raw["fit"].reshape(-1, 27).astype(np.float64).mean(0); scale = raw["fit"].reshape(-1, 27).astype(np.float64).std(0); scale[scale < 1e-8] = 1
    for role in raw:
        role_checks[role] = bool(sha256(output / f"{role}.npz") == manifest["artifacts"][role]["sha256"] and np.array_equal(saved[role]["raw_features"], raw[role]) and np.array_equal(saved[role]["normalized_features"], ((raw[role] - mean) / scale).astype(np.float32)) and np.array_equal(saved[role]["feature_mean"], mean) and np.array_equal(saved[role]["feature_scale"], scale))
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round733.preference-features.v1" and manifest.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(manifest), "training_bound": manifest.get("round731_training_result_id") == training.get("result_id"),
        "capacity_bound": manifest.get("round731_capacity_verification_evidence_id") == capacity.get("evidence_id") and capacity.get("status") == "passed", "source_bound": manifest.get("source_tensor_manifest_id") == source_manifest.get("manifest_id"), "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"),
        "fit_exact": role_checks["fit"], "selection_exact": role_checks["selection"], "calibration_exact": role_checks["calibration"], "fit_only_normalization": manifest.get("normalization_fit_role") == "fit_only",
        "feature_firewall": manifest.get("label_fields_in_features") == [] and manifest.get("feature_width") == 27, "role_firewall": manifest.get("accessed_source_roles") == ["fit", "selection", "calibration"] and manifest.get("previously_opened_outer_blocks_used") is False,
        "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round733.preference-features-verification.v1", "round": 733, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "fit_training_authorized": all(checks.values()), "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
