from __future__ import annotations

import json
from pathlib import Path

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round734_bayesian_contact_mode_filter import evaluate_filter


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round734-latent-rollout-tensors"; build = root / "build-round734-bayesian-filter"; freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); path = directory / "selection.npz"; data = load(path); results = []; index = 0
    for temperature in (0.1, 0.25, 0.5, 1.0, 2.0):
        for persistence in (0.0, 0.5, 1.0): results.append({"grid_index": index, **evaluate_filter(data, temperature, persistence)}); index += 1
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["grid_index"])); close = lambda a, b: abs(a - b) <= 2e-5; grid = all(all((actual[key] == saved[key] if isinstance(actual[key], int) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["grid_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round734.bayesian-filter-selection-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze), "tensor_bound": freeze.get("tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("tensor_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed", "selection_hash": freeze.get("selection_artifact_sha256") == sha256(path),
        "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round734_bayesian_contact_mode_filter_preregistration.json"), "grid_recomputed": grid, "choice_recomputed": freeze.get("chosen_grid_index") == chosen["grid_index"] and freeze.get("chosen_temperature") == chosen["temperature"] and freeze.get("chosen_persistence") == chosen["persistence"], "causal_action_matching": chosen["maximum_executed_action_match_error"] == 0,
        "role_firewall": freeze.get("accessed_role_files") == ["selection.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("calibration_opened") is False, "outer_firewall": freeze.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round734.bayesian-filter-selection-verification.v1", "round": 734, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "selection_freeze_id": stored_id, "calibration_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
