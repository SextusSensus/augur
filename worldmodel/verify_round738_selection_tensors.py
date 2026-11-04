from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round738-selection-tensors"; source = root / "data/round738-fresh-evaluation-corpus"; report = json.loads((directory / "manifest.json").read_text()); stored_id = report.pop("manifest_id"); path = directory / "selection.npz"; corpus = json.loads((source / "verification.json").read_text()); training = json.loads((root / "build-round738-near-tie-repair/training-verification.json").read_text()); source_manifest = json.loads((source / "manifest.json").read_text())
    with np.load(path, allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
    with np.load(source / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    indices = np.flatnonzero(data["seed_block"] == 0); checks = {"schema_status": report.get("schema") == "worldmodel.round738.selection-tensors.v1" and report.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(report), "source_bound": report.get("source_manifest_id") == source_manifest.get("manifest_id") and report.get("source_verification_evidence_id") == corpus.get("evidence_id") and corpus.get("status") == "passed", "training_bound": report.get("training_verification_evidence_id") == training.get("evidence_id") and training.get("status") == "passed", "artifact_hash": report.get("selection_artifact_sha256") == sha256(path), "inventory": saved["history"].shape == (128, 8, 204) and saved["query"].shape == (128, 8, 20) and saved["target_successor"].shape == (128, 8, 124), "source_targets_exact": np.array_equal(saved["original_index"], indices) and np.array_equal(saved["target_successor"], data["candidate_successor_states"][indices].reshape(128, 8, 124)) and np.array_equal(saved["target_utility"], data["candidate_utilities"][indices]), "selection_seeds_exact": set(saved["episode_seed"].tolist()) == set(range(738300, 738316)) and set(saved["seed_block"].tolist()) == {0}, "finite": bool(all(np.isfinite(saved[key]).all() for key in ("history", "query", "base_successor", "target_successor", "target_utility"))), "role_firewall": report.get("accessed_roles") == ["selection"] and report.get("calibration_opened") is False and report.get("outer_collected") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}; checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round738.selection-tensors-verification.v1", "round": 738, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "selection_authorized": all(checks.values()), "calibration_status": "sealed", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (directory / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
