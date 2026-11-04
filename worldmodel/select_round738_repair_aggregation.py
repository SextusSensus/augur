from __future__ import annotations

import json
from pathlib import Path

from select_round734_bayesian_filter import load
from select_round736_aggregation import aggregations, committed_metrics, member_scores
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round738-selection-tensors"; build = root / "build-round738-near-tie-repair"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); training = json.loads((build / "training-result.json").read_text()); path = directory / "selection.npz"
    if verification.get("status") != "passed" or not verification.get("selection_authorized") or sha256(path) != manifest.get("selection_artifact_sha256"): raise SystemExit("Round738 selection is not authorized")
    data = load(path); member = member_scores(root, data, training["runs"]); results = []
    for index, name in enumerate(("mean", "median", "lower_confidence_bound")): results.append({"aggregation_index": index, "aggregation": name, **committed_metrics(aggregations(member)[name], data["target_utility"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"])); freeze = {"schema": "worldmodel.round738.repair-aggregation-selection-freeze.v1", "round": 738, "status": "selection_complete_pending_independent_verification", "training_result_id": training["result_id"], "selection_tensor_manifest_id": manifest["manifest_id"], "selection_tensor_verification_evidence_id": verification["evidence_id"], "selection_artifact_sha256": sha256(path), "aggregation_results": results, "chosen_aggregation": chosen["aggregation"], "chosen_metrics": chosen, "epsilon_tolerance": .01, "accessed_role_files": ["selection.npz"], "calibration_opened": False, "outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; freeze["freeze_id"] = canonical_id(freeze); (build / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps(freeze, indent=2))


if __name__ == "__main__": main()
