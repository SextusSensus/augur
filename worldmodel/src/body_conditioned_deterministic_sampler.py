"""Version-stable receipt sampler and exact restart cursor for future training."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from .body_conditioned_execution_bundle import inspect_execution_bundle
from .body_conditioned_training_recipe import inspect_training_recipe
from .contracts import ContractValidationError


ROOT = Path(__file__).resolve().parents[1]


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("sampler JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "sampler JSON root differs")
    return value


def _plan(receipts: list[str], seed: int, epochs: int, microbatch_rows: int, accumulation: int) -> dict[str, Any]:
    epoch_plans = []
    global_microbatches = []
    for epoch in range(epochs):
        keyed = [(hashlib.sha256(f"worldmodel-sampler-v1:{seed}:{epoch}:{receipt}".encode()).hexdigest(), receipt) for receipt in receipts]
        permutation = [receipt for _, receipt in sorted(keyed)]
        microbatches = [permutation[index:index + microbatch_rows] for index in range(0, len(permutation), microbatch_rows)]
        start = len(global_microbatches)
        for index, rows in enumerate(microbatches):
            global_microbatches.append({"global_microbatch_index": len(global_microbatches), "epoch": epoch, "epoch_microbatch_index": index, "record_receipts": rows})
        epoch_plans.append({"epoch": epoch, "permutation": permutation, "microbatch_start": start, "microbatch_count": len(microbatches)})
    accumulation_groups = []
    for start in range(0, len(global_microbatches), accumulation):
        members = list(range(start, min(start + accumulation, len(global_microbatches))))
        accumulation_groups.append({"group_index": len(accumulation_groups), "microbatch_indices": members, "optimizer_boundary_after": members[-1], "complete": len(members) == accumulation})
    return {"epochs": epoch_plans, "global_microbatches": global_microbatches, "accumulation_groups": accumulation_groups}


def build_sampler_plan(bundle_directory: Path, recipe_directory: Path, epochs: int, output_directory: Path) -> dict[str, Any]:
    bundle_directory = bundle_directory.resolve()
    recipe_directory = recipe_directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory)
    recipe = inspect_training_recipe(recipe_directory)
    _reject(not isinstance(epochs, int) or isinstance(epochs, bool) or not 1 <= epochs <= 1_000_000, "sampler epoch count differs")
    seed = _json(recipe_directory / "source_recipe.json")["determinism"]["sampler_seed"]
    microbatch_rows = recipe["batching"]["microbatch_rows"]
    accumulation = recipe["batching"]["gradient_accumulation_steps"]
    plan = _plan(bundle["train_record_receipts"], seed, epochs, microbatch_rows, accumulation)
    scientific = {"schema": "worldmodel.body-conditioned-deterministic-sampler.v1", "algorithm": "sha256-receipt-permutation-v1", "bundle_id": bundle["bundle_id"], "compiled_recipe_id": recipe["compiled_recipe_id"], "train_record_receipts": bundle["train_record_receipts"], "seed": seed, "epoch_count": epochs, "microbatch_rows": microbatch_rows, "gradient_accumulation_steps": accumulation, **plan}
    sampler_id = hashlib.sha256(_bytes(scientific)).hexdigest()
    metadata = {**scientific, "sampler_id": sampler_id}
    status = {"deterministic": True, "restart_exact": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    output = output_directory.resolve()
    _reject(output != ROOT and ROOT not in output.parents, "sampler output escapes workspace")
    _reject(output.exists(), "sampler output already exists")
    temp = output.with_name(output.name + ".tmp-" + sampler_id[:16])
    _reject(temp.exists(), "sampler temporary output exists")
    try:
        temp.mkdir(parents=True)
        (temp / "sampler.json").write_bytes(_bytes(metadata))
        (temp / "status.json").write_bytes(_bytes(status))
        files = {p.name: _sha(p) for p in temp.iterdir() if p.is_file()}
        (temp / "artifact_manifest.json").write_bytes(_bytes({"schema": "worldmodel.body-conditioned-deterministic-sampler-manifest.v1", "sampler_id": sampler_id, "files": files}))
        temp.rename(output)
    except Exception:
        if temp.exists():
            shutil.rmtree(temp)
        raise
    return inspect_sampler_plan(output, bundle_directory, recipe_directory)


def inspect_sampler_plan(directory: Path, bundle_directory: Path, recipe_directory: Path) -> dict[str, Any]:
    directory = directory.resolve()
    bundle = inspect_execution_bundle(bundle_directory.resolve())
    recipe = inspect_training_recipe(recipe_directory.resolve())
    metadata = _json(directory / "sampler.json")
    status = _json(directory / "status.json")
    manifest = _json(directory / "artifact_manifest.json")
    files = {p.name: _sha(p) for p in directory.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-deterministic-sampler-manifest.v1", "sampler_id": metadata.get("sampler_id"), "files": files}, "sampler manifest differs")
    scientific = {k: v for k, v in metadata.items() if k != "sampler_id"}
    _reject(metadata.get("sampler_id") != hashlib.sha256(_bytes(scientific)).hexdigest(), "sampler identity differs")
    expected_plan = _plan(bundle["train_record_receipts"], metadata.get("seed"), metadata.get("epoch_count"), recipe["batching"]["microbatch_rows"], recipe["batching"]["gradient_accumulation_steps"])
    _reject(metadata.get("algorithm") != "sha256-receipt-permutation-v1" or metadata.get("bundle_id") != bundle["bundle_id"] or metadata.get("compiled_recipe_id") != recipe["compiled_recipe_id"] or metadata.get("train_record_receipts") != bundle["train_record_receipts"] or metadata.get("microbatch_rows") != recipe["batching"]["microbatch_rows"] or metadata.get("gradient_accumulation_steps") != recipe["batching"]["gradient_accumulation_steps"] or any(metadata.get(k) != v for k, v in expected_plan.items()), "sampler lineage or plan differs")
    expected_status = {"deterministic": True, "restart_exact": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0, "physical_execution_authorized": False}
    _reject(status != expected_status, "sampler status differs")
    return {"sampler_id": metadata["sampler_id"], "bundle_id": metadata["bundle_id"], "compiled_recipe_id": metadata["compiled_recipe_id"], "seed": metadata["seed"], "epoch_count": metadata["epoch_count"], "epochs": metadata["epochs"], "global_microbatches": metadata["global_microbatches"], "accumulation_groups": metadata["accumulation_groups"], "status": status}


def resume_sampler(directory: Path, bundle_directory: Path, recipe_directory: Path, next_global_microbatch_index: int) -> dict[str, Any]:
    plan = inspect_sampler_plan(directory, bundle_directory, recipe_directory)
    count = len(plan["global_microbatches"])
    _reject(not isinstance(next_global_microbatch_index, int) or isinstance(next_global_microbatch_index, bool) or not 0 <= next_global_microbatch_index <= count, "sampler resume cursor differs")
    remaining = plan["global_microbatches"][next_global_microbatch_index:]
    return {"sampler_id": plan["sampler_id"], "next_global_microbatch_index": next_global_microbatch_index, "remaining_microbatches": remaining, "complete": next_global_microbatch_index == count, "training_executed": False, "optimizer_steps": 0}


__all__ = ["build_sampler_plan", "inspect_sampler_plan", "resume_sampler"]
