from __future__ import annotations

import json
from pathlib import Path

import torch

from src.round680_decision_head import canonical_id, sha256
from src.round733_pairwise_preference_calibrator import PairwisePreferenceCalibrator
from train_round719_contact_residual_ranker import parameter_hash


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round733-pairwise-calibrators"; directory = root / "data/round733-preference-features"; result = json.loads((build / "training-result.json").read_text()); stored_id = result.pop("result_id"); manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); strict = True; hashes = []
    try:
        for run in result["runs"]:
            checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = PairwisePreferenceCalibrator(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); value = parameter_hash(model); hashes.append(value); strict &= value == run["parameter_hash"] and checkpoint["member"] == run["member"] and checkpoint["seed"] == run["seed"] and checkpoint["optimizer_steps"] == run["optimizer_steps"] == 6000
    except Exception: strict = False
    checks = {"schema_status": result.get("schema") == "worldmodel.round733.pairwise-calibrator-training-result.v1" and result.get("status") == "terminal_training_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(result), "source_bound": result.get("source_manifest_id") == manifest.get("manifest_id") and result.get("source_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed",
        "fit_hash": result.get("fit_artifact_sha256") == sha256(directory / "fit.npz") == manifest["artifacts"]["fit"]["sha256"], "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round733_pairwise_preference_calibrator_preregistration.json"), "inventory": result.get("member_count") == 3 and result.get("total_optimizer_steps") == 18000 and [run["seed"] for run in result["runs"]] == [73301, 73302, 73303],
        "objective": result.get("objective_weights") == {"utility_regression": 1.0, "pair_ranking": 1.0, "oracle_action_cross_entropy": 1.0}, "fixed_terminals": all(run["optimizer_steps"] == run["terminal_metrics"]["step"] == 6000 for run in result["runs"]), "checkpoint_hashes": all(sha256(root / run["checkpoint_path"]) == run["checkpoint_sha256"] for run in result["runs"]),
        "strict_load_parameters": strict, "independent_members": len(set(hashes)) == 3, "role_firewall": result.get("accessed_role_files") == ["fit.npz"] and result.get("forbidden_role_files_accessed") == [], "outer_firewall": result.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": result.get("round684_seeds_opened") is False and result.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round733.pairwise-calibrator-training-verification.v1", "round": 733, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "training_result_id": stored_id, "selection_authorized": all(checks.values()), "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
