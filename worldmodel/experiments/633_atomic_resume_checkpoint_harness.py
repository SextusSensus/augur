#!/usr/bin/env python3
"""Gate-6 atomic checkpoint, rollback, substitution, and resume audit."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_resume_checkpoint import build_initial_resume_checkpoint, inspect_resume_checkpoint, resume_from_checkpoint  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


BUNDLE = ROOT / "packages/round-633-body-conditioned-execution-bundle"
RECIPE = ROOT / "packages/round-633-body-conditioned-training-recipe"
NORMALIZATION = ROOT / "packages/round-633-body-conditioned-train-normalization"
SAMPLER = ROOT / "packages/round-633-body-conditioned-sampler-plan"
OPTIMIZER = ROOT / "packages/round-633-body-conditioned-optimizer-state"
PACKAGE = ROOT / "packages/round-633-body-conditioned-initial-checkpoint"
ZERO = "0" * 64


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def inspect(path: Path) -> dict[str, Any]:
    return inspect_resume_checkpoint(path, BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER)


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    persistent = inspect(PACKAGE)
    resume = resume_from_checkpoint(PACKAGE, BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, persistent["run_id"], 0, ZERO)
    controls = {
        "cross_run_resume_refused": refused(lambda: resume_from_checkpoint(PACKAGE, BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, "1" * 64, 0, ZERO)),
        "rollback_resume_refused": refused(lambda: resume_from_checkpoint(PACKAGE, BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, persistent["run_id"], 1, ZERO)),
        "wrong_parent_resume_refused": refused(lambda: resume_from_checkpoint(PACKAGE, BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, persistent["run_id"], 0, "2" * 64)),
    }
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-checkpoint-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-checkpoint-b-") as br:
        a, b = Path(ar), Path(br)
        left = build_initial_resume_checkpoint(BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, a / "checkpoint")
        right = build_initial_resume_checkpoint(BUNDLE, RECIPE, NORMALIZATION, SAMPLER, OPTIMIZER, b / "checkpoint")
        deterministic = left["checkpoint_id"] == right["checkpoint_id"] == persistent["checkpoint_id"] and all((a / "checkpoint" / p.name).read_bytes() == (b / "checkpoint" / p.name).read_bytes() == (PACKAGE / p.name).read_bytes() for p in (a / "checkpoint").iterdir())
        for index, filename in enumerate(("model.safetensors", "optimizer_state.safetensors", "normalization.safetensors", "sampler.json", "metrics.jsonl")):
            target = a / f"payload-{index}"
            shutil.copytree(PACKAGE, target)
            (target / filename).write_bytes(b"truncated")
            controls[filename + "_truncation_refused"] = refused(lambda p=target: inspect(p))
        missing = a / "missing"
        shutil.copytree(PACKAGE, missing)
        (missing / "metrics.jsonl").unlink()
        controls["missing_payload_refused"] = refused(lambda: inspect(missing))
        substitution = a / "substitution"
        shutil.copytree(PACKAGE, substitution)
        shutil.copy2(substitution / "normalization.safetensors", substitution / "model.safetensors")
        controls["cross_payload_substitution_refused"] = refused(lambda: inspect(substitution))
        semantic = a / "semantic"
        shutil.copytree(PACKAGE, semantic)
        metadata = json.loads((semantic / "checkpoint.json").read_text())
        metadata["state"]["optimizer_step"] = 1
        scientific = {k: v for k, v in metadata.items() if k != "checkpoint_id"}
        metadata["checkpoint_id"] = hashlib.sha256(canonical(scientific)).hexdigest()
        (semantic / "checkpoint.json").write_bytes(canonical(metadata))
        manifest = json.loads((semantic / "artifact_manifest.json").read_text())
        manifest["checkpoint_id"] = metadata["checkpoint_id"]
        manifest["files"]["checkpoint.json"] = hashlib.sha256((semantic / "checkpoint.json").read_bytes()).hexdigest()
        (semantic / "artifact_manifest.json").write_bytes(canonical(manifest))
        controls["rehashed_step_escalation_refused"] = refused(lambda: inspect(semantic))

    checks = {
        "atomic_directory_commit_recorded": persistent["status"]["atomic_commit"] is True,
        "no_temporary_checkpoint_left_behind": not any(PACKAGE.parent.glob(PACKAGE.name + ".tmp-*")),
        "all_five_resume_payloads_receipt_bound": set(persistent["payloads"]) == {"model.safetensors", "optimizer_state.safetensors", "normalization.safetensors", "sampler.json", "metrics.jsonl"},
        "model_payload_is_exact_initialized_checkpoint": persistent["payloads"]["model.safetensors"] == "79a80413135406f58de2572e19300024e58bcfb80565a143d3c6504106871b03",
        "initial_metrics_history_is_empty": persistent["payloads"]["metrics.jsonl"] == hashlib.sha256(b"").hexdigest(),
        "initial_sequence_and_parent_exact": persistent["checkpoint_sequence"] == 0 and persistent["parent_checkpoint_id"] == ZERO,
        "logical_state_all_zero_and_unopened": persistent["state"] == {"optimizer_step": 0, "scheduler_step": 0, "next_global_microbatch": 0, "gradient_accumulation_position": 0, "selected_checkpoint": False, "calibrated": False, "final_test_opened": False},
        "five_upstream_lineages_bound": all(persistent[key] for key in ("bundle_id", "compiled_recipe_id", "normalization_id", "sampler_id", "optimizer_state_id")),
        "valid_resume_reconstructs_exact_state": resume["resume_verified"] is True and resume["state"] == persistent["state"],
        "cross_run_rollback_parent_and_payload_attacks_refused": all(controls.values()),
        "byte_deterministic_checkpoint": deterministic,
        "checkpoint_is_initialized_only": persistent["status"]["initialized_only"] is True,
        "zero_rows_consumed": persistent["status"]["dataset_rows_consumed_for_training"] == 0,
        "zero_backward_calls": persistent["status"]["backward_calls"] == 0,
        "zero_optimizer_steps": persistent["status"]["optimizer_steps"] == 0,
        "zero_training_and_physical_authority": persistent["status"]["training_executed"] is False and persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.atomic-resume-checkpoint-evidence.v1",
        "status": "pass",
        "seal_gate": 6,
        "seal_gate_closed": True,
        "checkpoint_id": persistent["checkpoint_id"],
        "run_id": persistent["run_id"],
        "checkpoint_sequence": persistent["checkpoint_sequence"],
        "bundle_id": persistent["bundle_id"],
        "optimizer_state_id": persistent["optimizer_state_id"],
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
