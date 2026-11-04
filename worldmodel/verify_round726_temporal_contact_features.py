from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    output = root / "data/round726-temporal-contact-features"
    source_dir = root / "data/round725-multidomain-contact-corpus"
    manifest = json.loads((output / "manifest.json").read_text())
    source_manifest = json.loads((source_dir / "manifest.json").read_text())
    source_verification = json.loads((source_dir / "verification.json").read_text())
    stored_id = manifest.pop("manifest_id")
    with np.load(output / "features.npz", allow_pickle=False) as archive:
        saved = {key: archive[key].copy() for key in archive.files}
    with np.load(source_dir / "counterfactuals.npz", allow_pickle=False) as archive:
        data = {key: archive[key].copy() for key in archive.files}
    full_current = new_raw_features(root, data)
    current = full_current[:, :, :227]
    recomputed = np.empty((576, 8, 424), dtype=np.float32)
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(576)}
    history_valid = True
    for i in range(576):
        step = int(data["step_index"][i])
        previous = lookup.get((int(data["episode_seed"][i]), step - 1))
        if step == 0:
            state_delta = np.zeros(124, dtype=np.float32); edge_delta = np.zeros(72, dtype=np.float32); initial = 1.0
        elif previous is not None:
            history_valid &= int(data["domain_id"][previous]) == int(data["domain_id"][i])
            state_delta = (data["state"][i] - data["state"][previous]).reshape(-1)
            edge_delta = (data["edge_features"][i] - data["edge_features"][previous]).reshape(-1)
            initial = 0.0
        else:
            history_valid = False; state_delta = np.zeros(124); edge_delta = np.zeros(72); initial = 0.0
        history = np.concatenate([state_delta, edge_delta, [initial]]).astype(np.float32)
        recomputed[i] = np.concatenate([current[i], np.broadcast_to(history, (8, 197))], axis=1)
    checks = {
        "schema_status": manifest.get("schema") == "worldmodel.round726.temporal-contact-features.v1" and manifest.get("status") == "features_complete_pending_independent_verification",
        "manifest_identity": stored_id == canonical_id(manifest),
        "tensor_hash": manifest.get("tensor_sha256") == sha256(output / "features.npz"),
        "source_identity": manifest.get("source_manifest_id") == source_manifest.get("manifest_id") and manifest.get("source_verification_evidence_id") == source_verification.get("evidence_id"),
        "source_verified": source_verification.get("status") == "passed" and source_verification.get("checks_passed") == source_verification.get("checks_total"),
        "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round726_temporal_contact_generalization_preregistration.json"),
        "inventory": saved["features"].shape == (576, 8, 424) and set(saved["domain_id"].tolist()) == {0, 1, 2} and set(saved["role"].tolist()) == {"train"},
        "ordered_history": history_valid and len(lookup) == 576 and int(np.sum(saved["step_index"] == 0)) == 72,
        "exact_independent_recomputation": np.array_equal(saved["features"], recomputed),
        "labels_unchanged": np.array_equal(saved["utility_target"], data["candidate_utilities"]),
        "analytic_base_exact": np.array_equal(saved["analytic_base_score"], full_current[:, :, 475]),
        "candidate_invariant_history": bool(np.all(saved["features"][:, 1:, 227:] == saved["features"][:, :1, 227:])),
        "causal_initial_encoding": bool(np.all(saved["features"][saved["step_index"] == 0, :, 227:423] == 0) and np.all(saved["features"][saved["step_index"] == 0, :, 423] == 1)),
        "feature_firewall": manifest.get("label_fields_used_as_features") == [] and manifest.get("predicted_successor_features_used") is False and manifest.get("frozen_analytic_base_score_used_outside_neural_input") is True,
        "acceptance_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round726.temporal-contact-features-verification.v1", "round": 726,
        "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()),
        "checks_total": len(checks), "checks": checks, "manifest_id": stored_id,
        "leave_domain_out_training_authorized": all(checks.values()), "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence)
    (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
