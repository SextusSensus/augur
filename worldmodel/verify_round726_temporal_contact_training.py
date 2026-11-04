from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256
from src.round726_temporal_contact_ranker import TemporalContactResidualSetRanker


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round726-temporal-contact-training"
    source_dir = root / "data/round726-temporal-contact-features"
    result = json.loads((build / "training-result.json").read_text()); stored_id = result.pop("result_id")
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    with np.load(source_dir / "features.npz", allow_pickle=False) as data:
        features = data["features"].astype(np.float32); base = data["analytic_base_score"].astype(np.float32)
        truth = data["utility_target"].astype(np.float32); domain = data["domain_id"].astype(np.int64)
    recomputed = []; strict = True
    try:
        for run in result["runs"]:
            heldout = run["heldout_domain"]; valid = domain == heldout
            checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False)
            model = TemporalContactResidualSetRanker(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            normalized = ((features[valid] - checkpoint["feature_mean"].numpy()) / checkpoint["feature_scale"].numpy()).astype(np.float32)
            predictions = []
            with torch.inference_mode():
                for row in normalized:
                    predictions.append(model.forward_exact(torch.from_numpy(row)[None]).numpy())
            scores = base[valid] + np.asarray(predictions) * float(checkpoint["residual_scale"]) + float(checkpoint["residual_mean"])
            selected = np.argmax(scores, axis=1); heldout_truth = truth[valid]
            regret = heldout_truth.max(1) - heldout_truth[np.arange(len(heldout_truth)), selected]
            recomputed.append({"state_count": int(valid.sum()), "epsilon_optimal_rate": float(np.mean(regret <= .005)),
                "mean_selected_oracle_regret": float(np.mean(regret)), "maximum_selected_oracle_regret": float(np.max(regret)),
                "mean_selected_true_advantage": float(np.mean(heldout_truth[np.arange(len(heldout_truth)), selected] - heldout_truth[:, 0]))})
    except Exception:
        strict = False
    close = lambda a, b: abs(a - b) <= 1e-12
    metrics = strict and all(all((actual[key] == saved[key] if key == "state_count" else close(actual[key], saved[key])) for key in actual)
        for actual, saved in zip(recomputed, [run["heldout_validation"] for run in result["runs"]]))
    release = all(value["epsilon_optimal_rate"] >= .95 and value["mean_selected_oracle_regret"] <= .005 for value in recomputed)
    checks = {
        "schema_status": result.get("schema") == "worldmodel.round726.temporal-contact-training-result.v1" and result.get("status") == "terminal_training_complete_pending_independent_verification",
        "result_identity": stored_id == canonical_id(result),
        "source_identity": result.get("source_manifest_id") == manifest.get("manifest_id") and result.get("source_verification_evidence_id") == verification.get("evidence_id"),
        "source_verified": verification.get("status") == "passed" and verification.get("checks_passed") == verification.get("checks_total") == 15,
        "source_tensor": manifest.get("tensor_sha256") == sha256(source_dir / "features.npz"),
        "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round726_temporal_contact_generalization_preregistration.json"),
        "inventory": result.get("member_count") == 3 and result.get("total_optimizer_steps") == 12000 and [run["heldout_domain"] for run in result["runs"]] == [0, 1, 2],
        "feature_boundary": result.get("feature_width") == 424 and result.get("predicted_successor_features_used") is False,
        "fixed_terminals": all(run["optimizer_steps"] == run["terminal_metrics"]["step"] == 4000 for run in result["runs"]),
        "checkpoint_hashes": all(sha256(root / run["checkpoint_path"]) == run["checkpoint_sha256"] for run in result["runs"]),
        "independent_parameters": len({run["parameter_hash"] for run in result["runs"]}) == 3,
        "strict_load_and_metrics": metrics,
        "release_recomputed": result.get("all_leave_domain_out_release_gates_passed") == release and release is False and result.get("fresh_closed_loop_permission") == "denied",
        "firewalls": result.get("round684_access_count") == result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round726.temporal-contact-training-verification.v1", "round": 726,
        "status": "verified_rejected" if all(checks.values()) and not release else "verified_accepted" if all(checks.values()) else "verification_failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "training_result_id": stored_id, "heldout_validations": recomputed, "all_release_gates_passed": release,
        "fresh_closed_loop_permission": "granted" if release else "denied", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence)
    (build / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
