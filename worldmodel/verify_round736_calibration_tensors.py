from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; output = root / "data/round736-factorized-calibration-tensors"; source = root / "data/round736-fresh-development-corpus"; report = json.loads((output / "manifest.json").read_text()); stored_id = report.pop("manifest_id"); path = output / "calibration.npz"; source_manifest = json.loads((source / "manifest.json").read_text()); selection = json.loads((root / "build-round736-factorized-belief-value/selection-verification.json").read_text())
    with np.load(path, allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
    with np.load(source / "counterfactuals.npz", allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    indices = np.flatnonzero(data["seed_block"] == 4)
    checks = {"schema_status": report.get("schema") == "worldmodel.round736.factorized-calibration-tensors.v1" and report.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(report), "source_bound": report.get("source_manifest_id") == source_manifest.get("manifest_id"), "selection_bound": report.get("selection_verification_evidence_id") == selection.get("evidence_id") and selection.get("status") == "passed", "artifact_hash": report.get("calibration_artifact_sha256") == sha256(path), "inventory": report.get("state_count") == 128 and saved["history"].shape == (128, 8, 204) and saved["query"].shape == (128, 8, 20) and saved["target_successor"].shape == (128, 8, 124), "source_targets_exact": np.array_equal(saved["original_index"], indices) and np.array_equal(saved["target_successor"], data["candidate_successor_states"][indices].reshape(128, 8, 124)) and np.array_equal(saved["target_utility"], data["candidate_utilities"][indices]) and np.array_equal(saved["target_success"], data["candidate_successes"][indices]), "calibration_block_exact": set(saved["seed_block"].tolist()) == {4} and set(saved["episode_seed"].tolist()) == set(range(736400, 736416)), "finite": bool(all(np.isfinite(saved[key]).all() for key in ("history", "query", "base_successor", "target_successor", "target_utility", "target_success"))), "commitment_bound": report.get("implementation_commitment_sha256") == sha256(root / "specs/round736_calibration_implementation_commitment.json"), "outer_firewall": report.get("accessed_roles") == ["calibration"] and report.get("outer_collected") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round736.factorized-calibration-tensors-verification.v1", "round": 736, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "calibration_authorized": all(checks.values()), "outer_collection_permission": "denied", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
