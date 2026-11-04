from __future__ import annotations

import json
from pathlib import Path

from calibrate_round729_analytic_fallback import load
from select_round732_latent_mode_rule import predictions
from src.round680_decision_head import canonical_id, sha256
from src.round732_latent_mode_selectors import RULES, selector_scores
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; build = root / "build-round732-latent-selector"; directory = root / "data/round729-role-separated-dynamics-tensors"; freeze = json.loads((build / "selection-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); training = json.loads((source_build / "training-result.json").read_text()); capacity = json.loads((source_build / "capacity-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "selection.npz"; data = load(path)
    utilities, probabilities = predictions(root, data, training["runs"]); scores = selector_scores(utilities, probabilities); results = [{"rule_index": index, "rule": rule, **metrics(scores[rule], data["candidate_utilities"])} for index, rule in enumerate(RULES)]; chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["rule_index"])); close = lambda a, b: abs(a - b) <= 2e-5
    grid = all(all((actual[key] == saved[key] if isinstance(actual[key], (str, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["rule_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round732.latent-mode-selector-freeze.v1" and freeze.get("status") == "selection_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze), "training_bound": freeze.get("round731_training_result_id") == training.get("result_id"),
        "capacity_bound": freeze.get("round731_capacity_verification_evidence_id") == capacity.get("evidence_id") and capacity.get("status") == "passed", "tensor_bound": freeze.get("tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("selection_artifact_sha256") == sha256(path) == manifest["artifacts"]["selection"]["sha256"],
        "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round732_latent_mode_selector_preregistration.json"), "checkpoint_hashes": freeze.get("member_checkpoint_hashes") == [run["checkpoint_sha256"] for run in training["runs"]], "grid_recomputed": grid,
        "choice_recomputed": freeze.get("chosen_rule_index") == chosen["rule_index"] and freeze.get("chosen_rule") == chosen["rule"], "role_firewall": freeze.get("accessed_role_files") == ["selection.npz"] and freeze.get("forbidden_role_files_accessed") == [] and freeze.get("calibration_opened") is False,
        "outer_firewall": freeze.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round732.latent-mode-selector-selection-verification.v1", "round": 732, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "selection_freeze_id": stored_id,
        "calibration_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "selection-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
