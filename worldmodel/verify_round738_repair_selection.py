from __future__ import annotations

import json
from pathlib import Path

from select_round734_bayesian_filter import load
from select_round736_aggregation import aggregations, committed_metrics, member_scores
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round738-selection-tensors"; build = root / "build-round738-near-tie-repair"; freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); training = json.loads((build / "training-result.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); tensor_verification = json.loads((directory / "verification.json").read_text()); path = directory / "selection.npz"; data = load(path); member = member_scores(root, data, training["runs"]); results = []
    for index, name in enumerate(("mean", "median", "lower_confidence_bound")): results.append({"aggregation_index": index, "aggregation": name, **committed_metrics(aggregations(member)[name], data["target_utility"])})
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["aggregation_index"])); checks = {"schema_status": freeze.get("schema") == "worldmodel.round738.repair-aggregation-selection-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze), "training_bound": freeze.get("training_result_id") == training.get("result_id"), "tensor_bound": freeze.get("selection_tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("selection_tensor_verification_evidence_id") == tensor_verification.get("evidence_id") and tensor_verification.get("status") == "passed", "artifact_hash": freeze.get("selection_artifact_sha256") == sha256(path), "aggregations_recomputed": freeze.get("aggregation_results") == results, "choice_recomputed": freeze.get("chosen_aggregation") == chosen["aggregation"] and freeze.get("chosen_metrics") == chosen and freeze.get("epsilon_tolerance") == .01, "role_firewall": freeze.get("accessed_role_files") == ["selection.npz"] and freeze.get("calibration_opened") is False and freeze.get("outer_collected") is False, "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}; checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round738.repair-selection-verification.v1", "round": 738, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "selection_freeze_id": stored_id, "chosen_aggregation": chosen["aggregation"], "chosen_metrics": chosen, "calibration_materialization_authorized": all(checks.values()), "outer_collection_permission": "denied", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
