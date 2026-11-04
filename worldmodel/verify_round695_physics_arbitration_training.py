from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import canonical_id, sha256, tensor_tree_hash
from src.round688_residual_dynamics import ResidualSuccessorModel
from src.round693_graph_dynamics import GraphResidualDynamics
from src.round695_physics_arbitrator import PhysicsArbitrator
from train_round695_physics_arbitration import fold_inventory


def main() -> None:
    root = Path(__file__).resolve().parent
    directory = root / "build-round695-physics-arbitration-training"
    result = json.loads((directory / "training-result.json").read_text())
    target_dir = root / "data/round691-aggregated-dynamics-targets"
    target_manifest = json.loads((target_dir / "manifest.json").read_text())
    target_verification = json.loads((target_dir / "verification.json").read_text())
    with np.load(target_dir / "targets.npz", allow_pickle=False) as source:
        expected_state_folds = fold_inventory(source["source_round"], source["task_index"])
    with np.load(root / result["oof_prediction_path"], allow_pickle=False) as source:
        oof = {key: source[key].copy() for key in source.files}
    expected_candidate_folds = np.repeat(expected_state_folds[:, None], 8, axis=1).reshape(-1)
    expected_state_counts = {str(fold): int(np.sum(expected_state_folds == fold)) for fold in range(3)}
    expected_candidate_counts = {str(fold): int(np.sum(expected_candidate_folds == fold)) for fold in range(3)}
    base_keys = {(row["fold"], row["architecture"]) for row in result["base_runs"]}
    base_hashes, base_traces, exclusion = True, True, True
    for row in result["base_runs"]:
        checkpoint_path = root / row["checkpoint_path"]
        trace_path = root / row["trace_path"]
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        model = ResidualSuccessorModel() if row["architecture"] == "flat" else GraphResidualDynamics()
        model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        base_hashes &= row["checkpoint_sha256"] == sha256(checkpoint_path) and row["trace_sha256"] == sha256(trace_path) and row["parameter_hash"] == tensor_tree_hash(model.state_dict())
        trace = json.loads(trace_path.read_text())
        base_traces &= len(trace) == 31 and trace[0]["step"] == 1 and trace[-1]["step"] == 3000 and all(np.isfinite(list(item.values())).all() for item in trace)
        held = expected_candidate_counts[str(row["fold"])]
        exclusion &= checkpoint.get("held_fold_excluded") is True and checkpoint.get("fold") == row["fold"] and row["held_candidate_count"] == held and row["training_candidate_count"] == len(expected_candidate_folds) - held
    arbitrator_hashes, arbitrator_traces = True, True
    for row in result["arbitrator_runs"]:
        checkpoint_path = root / row["checkpoint_path"]; trace_path = root / row["trace_path"]
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False); model = PhysicsArbitrator(); model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        arbitrator_hashes &= row["checkpoint_sha256"] == sha256(checkpoint_path) and row["trace_sha256"] == sha256(trace_path) and row["parameter_hash"] == tensor_tree_hash(model.state_dict())
        trace = json.loads(trace_path.read_text()); arbitrator_traces &= len(trace) == 41 and trace[0]["step"] == 1 and trace[-1]["step"] == 4000 and all(np.isfinite(list(item.values())).all() for item in trace)
    checks = {
        "result_identity": result.get("result_id") == canonical_id({key: value for key, value in result.items() if key != "result_id"}),
        "training_bindings": result.get("training_manifest_id") == target_manifest["manifest_id"] and result.get("training_verification_evidence_id") == target_verification["evidence_id"] and result.get("preregistration_sha256") == sha256(root / "specs/round695_physics_arbitration_preregistration.json"),
        "fold_assignment_exact": np.array_equal(oof["state_fold"], expected_state_folds) and np.array_equal(oof["fold"], expected_candidate_folds),
        "fold_inventory_exact": result.get("state_fold_counts") == expected_state_counts and result.get("candidate_fold_counts") == expected_candidate_counts,
        "base_run_inventory": len(result.get("base_runs", [])) == 6 and base_keys == {(fold, architecture) for fold in range(3) for architecture in ("flat", "graph")},
        "held_fold_exclusion": exclusion,
        "base_artifact_hashes": base_hashes,
        "base_terminal_traces": base_traces,
        "oof_tensor_identity": result.get("oof_prediction_sha256") == sha256(root / result["oof_prediction_path"]),
        "oof_inventory": oof["flat_successor"].shape == oof["graph_successor"].shape == (16128, 4, 31) and oof["flat_utility"].shape == oof["graph_utility"].shape == (16128,) and oof["arbitration_features"].shape == oof["normalized_features"].shape == (16128, 41),
        "oof_finite": all(np.isfinite(value).all() for value in oof.values()),
        "arbitrator_inventory": len(result.get("arbitrator_runs", [])) == 3 and {row["seed"] for row in result["arbitrator_runs"]} == {69501, 69502, 69503},
        "arbitrator_artifact_hashes": arbitrator_hashes,
        "arbitrator_terminal_traces": arbitrator_traces,
        "evaluation_firewall": result.get("round693_evaluation_access_count") == result.get("round684_access_count") == result.get("round694_access_count") == result.get("round695_evaluation_access_count") == 0,
        "no_hardware": result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round695.physics-arbitration-training-verification.v1", "round": 695, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "training_result_id": result["result_id"], "new_evaluation_collection_authorized": all(checks.values()), "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    evidence["evidence_id"] = canonical_id(evidence); (directory / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__":
    main()
