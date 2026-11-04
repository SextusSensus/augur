from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round727-recurrent-dynamics-training"
    source_dir = root / "data/round727-recurrent-dynamics-tensors"; result = json.loads((build / "training-result.json").read_text()); stored_id = result.pop("result_id")
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    with np.load(source_dir / "tensors.npz", allow_pickle=False) as archive: t = {key: archive[key].copy() for key in archive.files}
    with np.load(root / "data/round725-multidomain-contact-corpus/counterfactuals.npz", allow_pickle=False) as archive: corpus = {key: archive[key].copy() for key in archive.files}
    recomputed = []; strict = True
    try:
        for run in result["runs"]:
            heldout = run["heldout_seed_block"]; valid = t["domain_id"] == heldout; indices = np.flatnonzero(valid)
            checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics()
            model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
            history = ((t["history"][valid] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32)
            query = ((t["query"][valid] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
            with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(t["history_length"][valid]), torch.from_numpy(query)).numpy()
            residual_scale = checkpoint["residual_scale"].numpy(); corrected = t["base_successor"][valid] + prediction * residual_scale
            target = t["target_successor"][valid]; active = t["target_mask"][valid].astype(bool); broadcast_scale = np.broadcast_to(residual_scale, corrected.shape)
            learned_rmse = float(np.sqrt(np.mean(((corrected - target)[active] / broadcast_scale[active]) ** 2)))
            baseline_rmse = float(np.sqrt(np.mean(((t["base_successor"][valid] - target)[active] / broadcast_scale[active]) ** 2)))
            predicted_utility = []
            for local, source_index in enumerate(indices): predicted_utility.append(prospective_task_utility(corrected[local:local + 1].reshape(1, 8, 4, 31), request_at(corpus, int(source_index)))[0])
            scores = np.asarray(predicted_utility); truth = corpus["candidate_utilities"][indices]; selected = np.argmax(scores, axis=1)
            regret = truth.max(1) - truth[np.arange(len(truth)), selected]
            recomputed.append({"analytic_normalized_rmse": baseline_rmse, "learned_normalized_rmse": learned_rmse,
                "successor_error_improved": learned_rmse < baseline_rmse, "state_count": len(indices),
                "epsilon_optimal_rate": float(np.mean(regret <= .005)), "mean_selected_oracle_regret": float(np.mean(regret)),
                "maximum_selected_oracle_regret": float(np.max(regret)),
                "mean_selected_true_advantage": float(np.mean(truth[np.arange(len(truth)), selected] - truth[:, 0]))})
    except Exception:
        strict = False
    # GRU reductions are not bitwise identical between CUDA training-time replay and
    # independent CPU checkpoint replay. This bound is far below any release gate
    # resolution; discrete selections and their regret values must still match.
    close = lambda a, b: abs(a - b) <= 2e-5
    metrics = strict and all(all((actual[key] == saved[key] if isinstance(actual[key], (bool, int)) else close(actual[key], saved[key])) for key in actual)
        for actual, saved in zip(recomputed, [run["validation"] for run in result["runs"]]))
    release = all(value["successor_error_improved"] and value["epsilon_optimal_rate"] >= .95 and value["mean_selected_oracle_regret"] <= .005 for value in recomputed)
    checks = {"schema_status": result.get("schema") == "worldmodel.round727.recurrent-structured-dynamics-training-result.v1" and result.get("status") == "terminal_training_complete_pending_independent_verification",
        "result_identity": stored_id == canonical_id(result), "source_identity": result.get("source_manifest_id") == manifest.get("manifest_id") and result.get("source_verification_evidence_id") == verification.get("evidence_id"),
        "source_verified": verification.get("status") == "passed" and verification.get("checks_passed") == verification.get("checks_total") == 15,
        "source_tensor": manifest.get("tensor_sha256") == sha256(source_dir / "tensors.npz"),
        "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round727_recurrent_structured_dynamics_preregistration.json"),
        "inventory": result.get("member_count") == 3 and result.get("total_optimizer_steps") == 18000 and [run["heldout_seed_block"] for run in result["runs"]] == [0, 1, 2],
        "fixed_terminals": result.get("fixed_terminal_checkpoints") is True and all(run["optimizer_steps"] == run["terminal_metrics"]["step"] == 6000 for run in result["runs"]),
        "checkpoint_hashes": all(sha256(root / run["checkpoint_path"]) == run["checkpoint_sha256"] for run in result["runs"]),
        "independent_parameters": len({run["parameter_hash"] for run in result["runs"]}) == 3, "strict_load_and_metrics": metrics,
        "successor_improvement_all_blocks": all(value["successor_error_improved"] for value in recomputed),
        "release_recomputed": result.get("all_release_gates_passed") == release and release is False and result.get("fresh_closed_loop_permission") == "denied",
        "firewalls": result.get("round684_access_count") == result.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round727.recurrent-structured-dynamics-training-verification.v1", "round": 727,
        "status": "verified_rejected" if all(checks.values()) and not release else "verified_accepted" if all(checks.values()) else "verification_failed",
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "training_result_id": stored_id,
        "heldout_validations": recomputed, "all_release_gates_passed": release, "fresh_closed_loop_permission": "granted" if release else "denied", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
