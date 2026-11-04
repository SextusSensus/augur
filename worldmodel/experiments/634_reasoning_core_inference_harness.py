#!/usr/bin/env python3
"""Gate-7 initialized reasoning-core execution, reduction, equivariance, and abstention audit."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

import torch
from safetensors.torch import load_file

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_environment_inference import (
    MODEL_INPUTS,
    _model,
    analytic_reduction_audit,
    build_environment_inference_package,
    enforce_observation_policy,
    inspect_environment_inference_package,
    validate_inference_config,
)
from src.contracts import ContractValidationError

GRAPH = ROOT / "packages/round-634-body-conditioned-environment-graph"
MEMORY = ROOT / "packages/round-634-environment-memory/final-state.json"
ADAPTER = ROOT / "examples/round634_graph_adapter/adapter.json"
CHECKPOINT = ROOT / "packages/round-633-body-conditioned-initial-checkpoint"
BINDING = ROOT / "packages/round-631-body-conditioned-pytorch-binding"
JOB = ROOT / "examples/round631_body_conditioned_training/job.json"
CONFIG = ROOT / "examples/round634_reasoning_inference/inference.json"
PACKAGE = ROOT / "packages/round-634-reasoning-core-inference"


def refused(function: Callable[[], Any]) -> bool:
    try:
        function()
    except (ContractValidationError, ValueError, KeyError, RuntimeError):
        return True
    return False


def inspect(package: Path):
    return inspect_environment_inference_package(package, GRAPH, MEMORY, ADAPTER, CHECKPOINT, BINDING, JOB, CONFIG)


def permutation_equivariant() -> bool:
    tensors = load_file(str(GRAPH / "graph-inputs.safetensors"), device="cpu")
    job = json.loads(JOB.read_text())
    model = _model(job, CHECKPOINT / "model.safetensors")
    base_inputs = {name: tensors[name].unsqueeze(0) for name in MODEL_INPUTS}
    analytic = tensors["analytic_next_body"].unsqueeze(0)
    permutation = torch.tensor([1, 0, *range(2, 16)], dtype=torch.int64)
    inverse = torch.empty_like(permutation); inverse[permutation] = torch.arange(16)
    changed = {name: value.clone() for name, value in base_inputs.items()}
    for name in ("body", "body_type", "body_mask"):
        changed[name] = changed[name].index_select(1, permutation)
    for name in ("relation_index", "joint_index", "contact_index"):
        changed[name] = inverse[changed[name]]
    changed_analytic = analytic.index_select(1, permutation)
    with torch.inference_mode():
        original = model(base_inputs, analytic)
        permuted = model(changed, changed_analytic)
    body_outputs = ("next_body", "bounded_residual", "aleatoric_scale", "body_contact_logits", "constraint_violation_logits", "body_mask")
    return all(torch.allclose(permuted[name], original[name].index_select(1, permutation), atol=2e-6, rtol=2e-6) for name in body_outputs) and all(torch.allclose(permuted[name], original[name], atol=2e-6, rtol=2e-6) for name in ("contact_mode_logits", "goal_conditioned_action_value", "feasibility_logit"))


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path); args = parser.parse_args()
    current = inspect(PACKAGE); predictions = current["predictions"]; metadata = current["metadata"]
    graph_tensors = load_file(str(GRAPH / "graph-inputs.safetensors"), device="cpu")
    policy = validate_inference_config(json.loads(CONFIG.read_text()))
    controls: dict[str, bool] = {}
    low = graph_tensors["body_uncertainty"].clone(); low[0, 12] = 0.1
    estimated = graph_tensors["body_estimated_mask"].clone(); estimated[0] = True
    controls["low_confidence_abstained"] = refused(lambda: enforce_observation_policy(graph_tensors["body_mask"], low, graph_tensors["body_estimated_mask"], policy))
    controls["estimated_body_abstained"] = refused(lambda: enforce_observation_policy(graph_tensors["body_mask"], graph_tensors["body_uncertainty"], estimated, policy))
    controls["invalid_policy_refused"] = refused(lambda: validate_inference_config({**policy, "minimum_observation_confidence": 1.1}))
    controls["nonfinite_uncertainty_refused"] = refused(lambda: enforce_observation_policy(graph_tensors["body_mask"], torch.full_like(graph_tensors["body_uncertainty"], float("nan")), graph_tensors["body_estimated_mask"], policy))
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round634-inference-") as directory:
        temp = Path(directory)
        first = build_environment_inference_package(GRAPH, MEMORY, ADAPTER, CHECKPOINT, BINDING, JOB, CONFIG, temp / "first")
        second = build_environment_inference_package(GRAPH, MEMORY, ADAPTER, CHECKPOINT, BINDING, JOB, CONFIG, temp / "second")
        deterministic = all((temp / "first" / item.name).read_bytes() == (temp / "second" / item.name).read_bytes() == (PACKAGE / item.name).read_bytes() for item in (temp / "first").iterdir())
        for name, filename, payload in (
            ("prediction_tamper_refused", "predictions.safetensors", b"bad"),
            ("metadata_tamper_refused", "inference.json", b"{}\n"),
            ("status_tamper_refused", "status.json", b"{}\n"),
        ):
            damaged = temp / name; shutil.copytree(PACKAGE, damaged); (damaged / filename).write_bytes(payload)
            controls[name] = refused(lambda damaged=damaged: inspect(damaged))
        damaged_checkpoint = temp / "checkpoint"; shutil.copytree(CHECKPOINT, damaged_checkpoint); (damaged_checkpoint / "model.safetensors").write_bytes(b"bad")
        controls["checkpoint_tamper_refused"] = refused(lambda: build_environment_inference_package(GRAPH, MEMORY, ADAPTER, damaged_checkpoint, BINDING, JOB, CONFIG, temp / "bad-output"))
        activated = temp / "activated"; shutil.copytree(CHECKPOINT, activated); status = json.loads((activated / "status.json").read_text()); status["training_executed"] = True; (activated / "status.json").write_text(json.dumps(status))
        controls["false_training_status_refused"] = refused(lambda: build_environment_inference_package(GRAPH, MEMORY, ADAPTER, activated, BINDING, JOB, CONFIG, temp / "activated-output"))
    valid = predictions["body_mask"]
    quaternions = predictions["next_body"][..., 3:7][valid]
    checks = {
        "actual_forward_inference_executed": metadata["runtime"]["forward_calls"] == 1 and metadata["status"]["model_inference_executed"],
        "exact_initialized_checkpoint_bound": metadata["checkpoint_model_sha256"] == "79a80413135406f58de2572e19300024e58bcfb80565a143d3c6504106871b03",
        "exact_environment_graph_bound": metadata["graph_canonical_tensor_sha256"] == "2f7bd5eb2e52b695640cf0175de4c9333550b5ae697cb55d9488245e39e307f7",
        "memory_state_lineage_bound": metadata["memory_state_id"] == "b9722142bd92a370fb077fe3e0c85864ac6d5b775c16bface0ce55615f89380d",
        "frozen_model_size_exact": metadata["model_parameter_count"] == 893476 and metadata["state_tensor_count"] == 123,
        "all_eleven_output_heads_present": len(predictions) == 11,
        "all_floating_outputs_finite": all(not torch.is_floating_point(value) or bool(torch.isfinite(value).all()) for value in predictions.values()),
        "next_body_shape_exact": tuple(predictions["next_body"].shape) == (1, 16, 13),
        "event_uncertainty_value_heads_exact": tuple(predictions["aleatoric_scale"].shape) == (1, 16, 12) and tuple(predictions["contact_mode_logits"].shape) == (1, 32, 3) and tuple(predictions["constraint_violation_logits"].shape) == (1, 16, 4) and tuple(predictions["goal_conditioned_action_value"].shape) == (1, 1),
        "valid_output_quaternions_unit": bool(torch.all(torch.abs(torch.linalg.vector_norm(quaternions, dim=-1) - 1.0) <= 1e-4)),
        "analytic_reduction_exact": analytic_reduction_audit(JOB, CHECKPOINT, graph_tensors),
        "body_permutation_equivariant": permutation_equivariant(),
        "uncertainty_and_estimate_abstention": controls["low_confidence_abstained"] and controls["estimated_body_abstained"],
        "all_policy_lineage_tamper_attacks_refused": all(controls.values()),
        "byte_deterministic_inference_package": deterministic,
        "initialized_output_visibly_untrained": metadata["status"]["initialized_only"] and metadata["status"]["outputs_are_untrained_fixture_evidence"] and not metadata["status"]["trained"],
        "not_evaluated_or_decision_eligible": not metadata["status"]["evaluated"] and not metadata["status"]["decision_eligible"],
        "zero_backward_and_optimizer_steps": metadata["runtime"]["backward_calls"] == metadata["runtime"]["optimizer_steps"] == 0,
        "raw_modalities_absent": metadata["status"]["raw_modalities_processed"] == [],
        "no_simulation_hardware_execution_authority": not any(metadata["status"][name] for name in ("simulation_eligible", "hardware_approved", "execution_authorized", "physical_execution_authorized")),
    }
    checks = {name: bool(value) for name, value in checks.items()}
    if not all(checks.values()):
        raise AssertionError({name: value for name, value in checks.items() if not value})
    result = {"schema": "worldmodel.round634.reasoning-core-inference-evidence.v1", "status": "pass", "seal_gate": 7, "seal_gate_closed": True, "inference_id": metadata["inference_id"], "checkpoint_model_sha256": metadata["checkpoint_model_sha256"], "graph_canonical_tensor_sha256": metadata["graph_canonical_tensor_sha256"], "controls": controls, "checks": checks, "checks_passed": sum(checks.values()), "checks_total": len(checks), "raw_modalities_processed": [], "actual_training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "decision_eligible": False, "physical_execution_authorized": False}
    result["evidence_identity"] = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
