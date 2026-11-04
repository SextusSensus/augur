from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


CERTIFICATE = ROOT / "data/round-659-external-aloha-neural-training-certificate.json"
OBJECTIVE = ROOT / "data/round-659-external-aloha-training-objective-certificate.json"
BUNDLE = ROOT / "build/round659-tensors"
CHECKPOINT = ROOT / "build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"
ABLATION_CHECKPOINT = ROOT / "build/round659-checkpoints/selected-aloha-state-only-ablation.safetensors"


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual.astype(np.float64) - predicted.astype(np.float64)) ** 2)))


def main() -> int:
    import torch
    from safetensors import safe_open
    from safetensors.torch import load_file

    certificate = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
    objective = json.loads(OBJECTIVE.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, passed: object) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    unsigned = dict(certificate)
    receipt = unsigned.pop("training_receipt_id", None)
    check(
        "training_certificate_is_content_addressed_and_has_exact_lineage",
        certificate.get("schema") == "worldmodel.round659.external-aloha-neural-training-certificate.v1"
        and receipt == hashlib.sha256(canonical(unsigned)).hexdigest()
        and certificate.get("training_objective_receipt_id") == "8f17c91f9caf1f3ba7e56dce92dfce1d05082a86d68af5976fff47bf093436b6"
        and certificate.get("training_objective_evidence_identity") == "c1ccff3e0a536a97646482b77cb2cd7a6900af94fa1766f8eb7a9a06ce784dda",
    )
    check(
        "six_precommitted_models_completed_all_epochs_and_steps",
        certificate.get("models_trained") == 6
        and certificate.get("optimizer_steps_completed") == 19800
        and len(certificate.get("conditioned_runs", [])) == 3
        and len(certificate.get("state_only_ablation_runs", [])) == 3
        and all(row["epochs_completed"] == 60 and row["optimizer_steps"] == 3300 for row in certificate["conditioned_runs"] + certificate["state_only_ablation_runs"]),
    )
    check(
        "all_metrics_are_finite",
        all(math.isfinite(float(value)) for row in certificate["conditioned_runs"] + certificate["state_only_ablation_runs"] for key, value in row.items() if key not in {"seed", "epochs_completed", "optimizer_steps"}),
    )
    conditioned = certificate["conditioned_runs"]
    ablated = certificate["state_only_ablation_runs"]
    selected = min(conditioned, key=lambda row: (row["calibration_native_rmse"], row["seed"]))
    check(
        "selection_uses_calibration_only_and_returns_exact_best_seed",
        certificate.get("selection_metric") == "calibration_native_rmse"
        and certificate.get("selected_seed") == selected["seed"] == 65901
        and certificate.get("selected_calibration_native_rmse") == selected["calibration_native_rmse"],
    )
    check(
        "conditioned_model_beats_persistence_threshold",
        selected["calibration_native_rmse"] <= 0.8 * certificate["persistence_calibration_rmse"],
    )
    check(
        "conditioned_model_beats_strongest_non_neural_threshold",
        selected["calibration_native_rmse"] <= 0.98 * certificate["servo_gain_calibration_rmse"],
    )
    check(
        "conditioned_model_outperforms_matched_state_only_ablation",
        selected["calibration_native_rmse"] < min(row["calibration_native_rmse"] for row in ablated)
        and certificate["best_state_only_calibration_native_rmse"] == min(row["calibration_native_rmse"] for row in ablated)
        and certificate["selected_ablation_seed"] == min(ablated, key=lambda row: (row["calibration_native_rmse"], row["seed"]))["seed"],
    )
    values = np.asarray([row["calibration_native_rmse"] for row in conditioned], dtype=np.float64)
    check(
        "seed_variability_is_recomputed_and_within_threshold",
        abs(float(values.std() / values.mean()) - certificate["seed_rmse_coefficient_of_variation"]) < 1e-15
        and certificate["seed_rmse_coefficient_of_variation"] <= 0.15,
    )
    check(
        "calibration_acceptance_is_supported_not_asserted",
        certificate.get("status") == "calibration-accepted" and certificate.get("calibration_accepted") is True,
    )
    check(
        "checkpoint_hash_and_size_are_exact_and_bounded",
        CHECKPOINT.is_file()
        and hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() == certificate["checkpoint_sha256"]
        and CHECKPOINT.stat().st_size == certificate["checkpoint_bytes"] <= objective["resource_bounds"]["maximum_checkpoint_bytes"]
        and ABLATION_CHECKPOINT.is_file()
        and hashlib.sha256(ABLATION_CHECKPOINT.read_bytes()).hexdigest() == certificate["ablation_checkpoint_sha256"]
        and ABLATION_CHECKPOINT.stat().st_size == certificate["ablation_checkpoint_bytes"] <= objective["resource_bounds"]["maximum_checkpoint_bytes"],
    )
    with safe_open(str(CHECKPOINT), framework="pt", device="cpu") as handle:
        metadata = handle.metadata()
        keys = tuple(handle.keys())
    expected_keys = ("0.bias", "0.weight", "2.bias", "2.weight", "4.bias", "4.weight")
    check(
        "checkpoint_metadata_and_tensor_keys_are_exact",
        metadata == {
            "schema": "worldmodel.round659.selected-aloha-residual-mlp.v1",
            "objective_receipt": certificate["training_objective_receipt_id"],
            "selected_seed": "65901",
            "input_dimension": "42",
            "output_dimension": "14",
        }
        and keys == expected_keys,
    )
    state = load_file(str(CHECKPOINT), device="cpu")
    shapes = {key: tuple(value.shape) for key, value in state.items()}
    check(
        "checkpoint_architecture_parameter_count_and_values_are_valid",
        shapes == {"0.weight": (128, 42), "0.bias": (128,), "2.weight": (128, 128), "2.bias": (128,), "4.weight": (14, 128), "4.bias": (14,)}
        and sum(value.numel() for value in state.values()) == 23822
        and all(bool(torch.isfinite(value).all()) for value in state.values()),
    )
    model = torch.nn.Sequential(torch.nn.Linear(42, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))
    model.load_state_dict(state)
    model.eval()
    cx = np.load(BUNDLE / "calibration-input.npy", allow_pickle=False)
    cy = np.load(BUNDLE / "calibration-target.npy", allow_pickle=False)
    input_mean = np.asarray(objective["normalization"]["input"]["mean"], dtype=np.float64)
    input_std = np.asarray(objective["normalization"]["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(objective["normalization"]["target"]["mean"], dtype=np.float64)
    target_std = np.asarray(objective["normalization"]["target"]["std"], dtype=np.float64)
    normalized = ((cx.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    with torch.inference_mode():
        prediction = model(torch.from_numpy(normalized)).numpy().astype(np.float64) * target_std + target_mean
    recomputed_rmse = rmse(cy, prediction)
    check(
        "selected_checkpoint_recomputes_reported_calibration_metric",
        abs(recomputed_rmse - certificate["selected_calibration_native_rmse"]) < 1e-12,
    )
    check(
        "source_training_and_calibration_tensors_are_still_exact",
        all(hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() == digest for name, digest in certificate["source_tensor_sha256"].items()),
    )
    check(
        "training_runtime_is_deterministic_cpu_and_resource_bounded",
        certificate["framework"]["device"] == "cpu"
        and certificate["deterministic_algorithms"] is True
        and certificate["torch_threads"] == 1
        and certificate["models_trained"] <= objective["resource_bounds"]["maximum_models"],
    )
    check(
        "blind_test_visual_hardware_and_deployment_authority_remain_closed",
        certificate["test_input_rows_read"] == certificate["test_target_rows_read"] == 0
        and certificate["test_targets_opened"] is False
        and certificate["test_metrics_computed"] is False
        and certificate["neural_training_executed"] is True
        and certificate["visual_features_used"] is False
        and certificate["hardware_dispatch_performed"] is False
        and certificate["deployment_approved"] is False
        and certificate["physical_execution_authorized"] is False
        and not (BUNDLE / "test-target.npy").exists(),
    )
    passed = sum(int(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round659.external-aloha-neural-training-evidence.v1",
        "round": 659,
        "gate": 6,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "training_receipt_id": receipt,
        "selected_checkpoint_sha256": certificate["checkpoint_sha256"],
        "models_trained": certificate["models_trained"],
        "optimizer_steps_completed": certificate["optimizer_steps_completed"],
        "selected_seed": certificate["selected_seed"],
        "selected_calibration_native_rmse": certificate["selected_calibration_native_rmse"],
        "best_state_only_calibration_native_rmse": certificate["best_state_only_calibration_native_rmse"],
        "test_rows_read": 0,
        "test_targets_opened": False,
        "test_metrics_computed": False,
        "authentic_neural_training_accepted": certificate["calibration_accepted"],
        "visual_processing_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-659-external-aloha-neural-training-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
