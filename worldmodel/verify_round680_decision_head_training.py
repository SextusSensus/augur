from __future__ import annotations

import json
from pathlib import Path

import torch

from src.round680_decision_head import SharedDecisionValueHead, canonical_id, sha256, tensor_tree_hash


def main() -> None:
    root = Path(__file__).resolve().parent
    output = root / "build-round680-decision-head-training"
    result_path = output / "training-result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    unsigned = {key: value for key, value in result.items() if key != "result_id"}
    run_checks = []
    parameter_hashes = []
    for row in result.get("runs", []):
        checkpoint_path = root / row["checkpoint_path"]
        trace_path = root / row["trace_path"]
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        model = SharedDecisionValueHead(); model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        parameter_hash = tensor_tree_hash(model.state_dict()); parameter_hashes.append(parameter_hash)
        run_checks.append(
            checkpoint.get("schema") == "worldmodel.round680.shared-decision-value-head-checkpoint.v1"
            and checkpoint.get("round") == 680 and checkpoint.get("seed") == row.get("seed")
            and checkpoint.get("optimizer_steps") == row.get("optimizer_steps") == 3000
            and checkpoint.get("development_test_access_during_training") is False
            and checkpoint.get("success_loss_enabled") is False
            and sha256(checkpoint_path) == row.get("checkpoint_sha256")
            and sha256(trace_path) == row.get("trace_sha256")
            and parameter_hash == row.get("parameter_hash")
            and trace[0]["step"] == 1 and trace[-1]["step"] == 3000
            and all(trace[index]["step"] < trace[index + 1]["step"] for index in range(len(trace) - 1))
        )
    checks = {
        "schema_round_status": result.get("schema") == "worldmodel.round680.integrated-decision-head-training-result.v1" and result.get("round") == 680 and result.get("status") == "fixed_terminal_training_complete_development_test_unopened",
        "result_identity": result.get("result_id") == canonical_id(unsigned),
        "feature_manifest_bound": result.get("feature_manifest_id") == "99fa1cf5e9cdce667ae2f2a35e4c3c1065465df0ee7621f999e0f55e4daf29b3",
        "feature_verification_bound": result.get("feature_verification_evidence_id") == "1fce621afcb4a7ba92ed1229998c65b0d8b42d4735a58d26d8d371e9d6fa9a7a",
        "three_runs": result.get("member_count") == 3 and len(result.get("runs", [])) == 3,
        "frozen_seed_set": {row.get("seed") for row in result.get("runs", [])} == {68001, 68002, 68003},
        "all_runs_strictly_load": all(run_checks),
        "unique_parameter_states": len(set(parameter_hashes)) == 3,
        "parameter_count_exact": all(row.get("trainable_parameter_count") == 156161 for row in result.get("runs", [])),
        "optimizer_steps_exact": result.get("total_optimizer_steps") == 9000 and sum(row.get("optimizer_steps", 0) for row in result.get("runs", [])) == 9000,
        "candidate_consumption_exact": sum(row.get("candidate_examples_consumed", 0) for row in result.get("runs", [])) == 4608000,
        "terminal_checkpoint_only": all("terminal" in row.get("checkpoint_path", "") for row in result.get("runs", [])),
        "success_loss_correctly_disabled": result.get("success_positive_training_count") == 0 and result.get("success_loss_enabled") is False,
        "development_test_unopened": result.get("development_test_access_count") == 0,
        "fresh_g4_unopened": result.get("fresh_g4_access_count") == 0,
        "no_hardware": result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round680.decision-head-training-verification.v1", "round": 680, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "training_result_id": result.get("result_id"), "claim_boundary": "training integrity only; calibration and development-test capability remain unopened"}
    evidence["evidence_id"] = canonical_id(evidence)
    (output / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("status", "checks_passed", "checks_total", "evidence_id")}, indent=2))
    if evidence["status"] != "passed": raise SystemExit(1)


if __name__ == "__main__": main()
