from __future__ import annotations

import json
from pathlib import Path

import torch

from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from train_round719_contact_residual_ranker import parameter_hash


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; directory = root / "data/round729-role-separated-dynamics-tensors"
    result = json.loads((build / "training-result.json").read_text()); stored_id = result.pop("result_id"); manifest = json.loads((directory / "manifest.json").read_text()); source_verification = json.loads((directory / "verification.json").read_text()); strict = True; hashes = []
    try:
        for run in result["runs"]:
            checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True)
            strict &= checkpoint["member"] == run["member"] and checkpoint["seed"] == run["seed"] and checkpoint["optimizer_steps"] == run["optimizer_steps"] == 6000 and checkpoint["source_manifest_id"] == manifest["manifest_id"] and parameter_hash(model) == run["parameter_hash"]
            hashes.append(parameter_hash(model))
    except Exception: strict = False
    checks = {"schema_status": result.get("schema") == "worldmodel.round730.probabilistic-dynamics-ensemble-training.v1" and result.get("status") == "terminal_training_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(result),
        "source_identity": result.get("source_manifest_id") == manifest.get("manifest_id") and result.get("source_verification_evidence_id") == source_verification.get("evidence_id"), "source_verified": source_verification.get("status") == "passed" and source_verification.get("checks_passed") == source_verification.get("checks_total") == 14,
        "fit_hash": result.get("fit_artifact_sha256") == sha256(directory / "fit.npz") == manifest["artifacts"]["fit"]["sha256"], "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"),
        "inventory": result.get("member_count") == 5 and result.get("total_optimizer_steps") == 30000 and [run["seed"] for run in result["runs"]] == list(range(73001, 73006)),
        "objective": result.get("objective_weights") == {"dynamics": 1.0, "utility": 1.0, "ranking": 4.0}, "checkpoint_hashes": all(sha256(root / run["checkpoint_path"]) == run["checkpoint_sha256"] for run in result["runs"]),
        "strict_load_metadata_parameters": strict, "independent_members": len(set(hashes)) == 5, "role_firewall": result.get("accessed_role_files") == ["fit.npz"] and result.get("forbidden_role_files_accessed") == [] and result.get("selection_opened") is False and result.get("calibration_opened") is False,
        "outer_firewall": result.get("round729_opened_outer_blocks_used") is False and result.get("new_outer_collected") is False, "acceptance_hardware_firewall": result.get("round684_seeds_opened") is False and result.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.probabilistic-dynamics-ensemble-training-verification.v1", "round": 730, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "training_result_id": stored_id, "selection_authorized": all(checks.values()), "new_outer_collection_permission": "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
