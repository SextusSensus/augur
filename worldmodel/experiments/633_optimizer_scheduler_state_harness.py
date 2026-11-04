#!/usr/bin/env python3
"""Gate-5 typed zero-step optimizer/scheduler/RNG-state audit."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

import torch
from safetensors.torch import load as safe_load, save as safe_save

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_optimizer_state import build_optimizer_state, inspect_optimizer_state  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


BUNDLE = ROOT / "packages/round-633-body-conditioned-execution-bundle"
RECIPE = ROOT / "packages/round-633-body-conditioned-training-recipe"
NORMALIZATION = ROOT / "packages/round-633-body-conditioned-train-normalization"
SAMPLER = ROOT / "packages/round-633-body-conditioned-sampler-plan"
PACKAGE = ROOT / "packages/round-633-body-conditioned-optimizer-state"


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def inspect(path: Path) -> dict[str, Any]:
    return inspect_optimizer_state(path, BUNDLE, RECIPE, NORMALIZATION, SAMPLER)


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    persistent = inspect(PACKAGE)
    tensors = safe_load((PACKAGE / "optimizer_state.safetensors").read_bytes())
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-optimizer-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-optimizer-b-") as br:
        a, b = Path(ar), Path(br)
        left = build_optimizer_state(BUNDLE, RECIPE, NORMALIZATION, SAMPLER, a / "state")
        right = build_optimizer_state(BUNDLE, RECIPE, NORMALIZATION, SAMPLER, b / "state")
        deterministic = left["optimizer_state_id"] == right["optimizer_state_id"] == persistent["optimizer_state_id"] and all((a / "state" / p.name).read_bytes() == (b / "state" / p.name).read_bytes() == (PACKAGE / p.name).read_bytes() for p in (a / "state").iterdir())
        attacks = {"state_bytes_tamper_refused": ("optimizer_state.safetensors", b"tampered"), "metadata_tamper_refused": ("optimizer_state.json", b"{}\n"), "status_tamper_refused": ("status.json", b"{}\n")}
        for index, (name, (relative, payload)) in enumerate(attacks.items()):
            target = a / f"tamper-{index}"
            shutil.copytree(PACKAGE, target)
            (target / relative).write_bytes(payload)
            controls[name] = refused(lambda p=target: inspect(p))
        semantic = a / "semantic-moment-tamper"
        shutil.copytree(PACKAGE, semantic)
        altered = safe_load((semantic / "optimizer_state.safetensors").read_bytes())
        key = next(k for k in sorted(altered) if k.startswith("exp_avg__"))
        altered[key] = altered[key].clone()
        altered[key].view(-1)[0] = 1.0
        payload = safe_save(dict(sorted(altered.items())))
        (semantic / "optimizer_state.safetensors").write_bytes(payload)
        metadata = json.loads((semantic / "optimizer_state.json").read_text())
        metadata["state_tensors_sha256"] = hashlib.sha256(payload).hexdigest()
        scientific = {k: v for k, v in metadata.items() if k != "optimizer_state_id"}
        metadata["optimizer_state_id"] = hashlib.sha256(canonical(scientific)).hexdigest()
        (semantic / "optimizer_state.json").write_bytes(canonical(metadata))
        manifest = json.loads((semantic / "artifact_manifest.json").read_text())
        manifest["optimizer_state_id"] = metadata["optimizer_state_id"]
        manifest["files"]["optimizer_state.safetensors"] = hashlib.sha256(payload).hexdigest()
        manifest["files"]["optimizer_state.json"] = hashlib.sha256((semantic / "optimizer_state.json").read_bytes()).hexdigest()
        (semantic / "artifact_manifest.json").write_bytes(canonical(manifest))
        controls["rehashed_nonzero_moment_refused"] = refused(lambda: inspect(semantic))

    moment1 = [v for k, v in tensors.items() if k.startswith("exp_avg__")]
    moment2 = [v for k, v in tensors.items() if k.startswith("exp_avg_sq__")]
    scalar = lambda name: tensors[name].item()
    checks = {
        "all_893476_trainable_parameters_bound": persistent["trainable_parameter_count"] == 893476,
        "all_123_parameter_tensors_bound": persistent["trainable_parameter_tensors"] == len(moment1) == len(moment2) == 123,
        "two_moments_per_parameter_plus_runtime_state": persistent["state_tensor_count"] == 2 * 123 + 7 == 253,
        "all_adamw_moments_explicitly_zero": all(bool(torch.all(value == 0)) for value in moment1 + moment2),
        "optimizer_and_scheduler_at_step_zero": scalar("optimizer_step") == scalar("scheduler_step") == 0 and persistent["runtime"]["optimizer"]["step"] == persistent["runtime"]["scheduler"]["step"] == 0,
        "warmup_learning_rate_starts_at_zero": scalar("current_learning_rate") == persistent["runtime"]["scheduler"]["current_learning_rate"] == 0.0,
        "sampler_and_accumulation_start_at_zero": scalar("sampler_next_global_microbatch") == scalar("gradient_accumulation_position") == 0,
        "torch_rng_state_receipt_bound": hashlib.sha256(bytes(tensors["torch_cpu_rng_state"].numpy())).hexdigest() == persistent["runtime"]["rng"]["torch_cpu_state_sha256"],
        "gradient_scaler_explicitly_disabled": scalar("gradient_scale") == 1.0 and persistent["runtime"]["gradient_scaler"]["enabled"] is False,
        "four_upstream_identities_bound": all(persistent[key] for key in ("bundle_id", "compiled_recipe_id", "normalization_id", "sampler_id")),
        "byte_deterministic_state": deterministic,
        "all_byte_semantic_and_authority_tampering_refused": all(controls.values()),
        "zero_rows_backward_and_optimizer_steps": persistent["status"]["dataset_rows_consumed_for_training"] == persistent["status"]["backward_calls"] == persistent["status"]["optimizer_steps"] == 0,
        "initialized_only_not_trained": persistent["status"]["initialized_only"] is True and persistent["status"]["training_executed"] is False,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.optimizer-scheduler-state-evidence.v1",
        "status": "pass",
        "seal_gate": 5,
        "seal_gate_closed": True,
        "optimizer_state_id": persistent["optimizer_state_id"],
        "bundle_id": persistent["bundle_id"],
        "compiled_recipe_id": persistent["compiled_recipe_id"],
        "normalization_id": persistent["normalization_id"],
        "sampler_id": persistent["sampler_id"],
        "trainable_parameter_count": persistent["trainable_parameter_count"],
        "trainable_parameter_tensors": persistent["trainable_parameter_tensors"],
        "state_tensor_count": persistent["state_tensor_count"],
        "controls": controls,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "actual_training_executed": False,
        "dataset_rows_consumed_for_training": 0,
        "backward_calls": 0,
        "optimizer_steps": 0,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
