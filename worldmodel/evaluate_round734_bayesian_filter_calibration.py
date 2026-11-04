from __future__ import annotations

import json
from pathlib import Path

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round734_bayesian_contact_mode_filter import evaluate_filter


def main() -> None:
    root = Path(__file__).resolve().parent
    directory = root / "data/round734-latent-rollout-tensors"
    build = root / "build-round734-bayesian-filter"
    freeze = json.loads((build / "selection-freeze.json").read_text())
    verification = json.loads((build / "selection-verification.json").read_text())
    manifest = json.loads((directory / "manifest.json").read_text())
    path = directory / "calibration.npz"
    if verification.get("status") != "passed" or not verification.get("calibration_authorized"):
        raise SystemExit("Round734 calibration is not authorized")
    if verification.get("selection_freeze_id") != freeze.get("freeze_id"):
        raise SystemExit("Round734 selection lineage differs")
    if sha256(path) != manifest["artifacts"]["calibration"]["sha256"]:
        raise SystemExit("Round734 calibration artifact differs")

    value = evaluate_filter(load(path), freeze["chosen_temperature"], freeze["chosen_persistence"])
    epsilon = value["epsilon_optimal_rate"] >= 0.97
    regret = value["mean_selected_oracle_regret"] <= 0.01
    entropy = value["mean_entropy_decrease"] > 0.0
    passed = epsilon and regret and entropy
    report = {
        "schema": "worldmodel.round734.bayesian-filter-calibration-gate.v1",
        "round": 734,
        "status": "calibration_complete_pending_independent_verification",
        "selection_freeze_id": freeze["freeze_id"],
        "selection_verification_evidence_id": verification["evidence_id"],
        "tensor_manifest_id": manifest["manifest_id"],
        "calibration_artifact_sha256": sha256(path),
        "chosen_temperature": freeze["chosen_temperature"],
        "chosen_persistence": freeze["chosen_persistence"],
        "calibration_metrics": value,
        "epsilon_gate_passed": epsilon,
        "regret_gate_passed": regret,
        "entropy_gate_passed": entropy,
        "all_calibration_gates_passed": passed,
        "new_outer_collection_permission": "pending_independent_verification" if passed else "denied",
        "accessed_role_files": ["calibration.npz"],
        "forbidden_role_files_accessed": [],
        "previously_opened_outer_blocks_used": False,
        "round684_seeds_opened": False,
        "hardware_dispatch_count": 0,
    }
    report["result_id"] = canonical_id(report)
    (build / "calibration-result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
