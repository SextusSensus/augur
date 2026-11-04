#!/usr/bin/env python3
"""Gate-2 immutable train-only execution-bundle audit."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

from safetensors.torch import load as safe_load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_execution_bundle import build_execution_bundle, inspect_execution_bundle  # noqa: E402
from src.body_conditioned_heldout_evaluation import load_prediction_request  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


ONBOARDING = ROOT / "packages/round-632-arm-onboarding"
RECIPE = ROOT / "packages/round-633-body-conditioned-training-recipe"
BINDING = ROOT / "packages/round-631-body-conditioned-pytorch-binding"
PACKAGE = ROOT / "packages/round-633-body-conditioned-execution-bundle"


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    persistent = inspect_execution_bundle(PACKAGE)
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-bundle-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-bundle-b-") as br:
        a, b = Path(ar), Path(br)
        left = build_execution_bundle(ONBOARDING, RECIPE, BINDING, a / "bundle")
        right = build_execution_bundle(ONBOARDING, RECIPE, BINDING, b / "bundle")
        left_files = {p.relative_to(a / "bundle").as_posix(): p.read_bytes() for p in (a / "bundle").rglob("*") if p.is_file()}
        right_files = {p.relative_to(b / "bundle").as_posix(): p.read_bytes() for p in (b / "bundle").rglob("*") if p.is_file()}
        persistent_files = {p.relative_to(PACKAGE).as_posix(): p.read_bytes() for p in PACKAGE.rglob("*") if p.is_file()}
        deterministic = left["bundle_id"] == right["bundle_id"] == persistent["bundle_id"] and left_files == right_files == persistent_files
        relocated = b / "relocated"
        shutil.copytree(PACKAGE, relocated)
        relocation = inspect_execution_bundle(relocated)

        attacks = {
            "train_tensor_tamper_refused": ("train.safetensors", b"tampered"),
            "bundle_metadata_tamper_refused": ("bundle.json", b"{}\n"),
            "status_escalation_tamper_refused": ("status.json", b"{}\n"),
            "binding_checkpoint_tamper_refused": ("binding/initialized_model.safetensors", b"tampered"),
            "recipe_tamper_refused": ("recipe/compiled_recipe.json", b"{}\n"),
            "heldout_request_tamper_refused": ("heldout/test/request/request.safetensors", b"tampered"),
            "onboarding_provenance_tamper_refused": ("provenance/onboarding.json", b"{}\n"),
        }
        for index, (name, (relative, payload)) in enumerate(attacks.items()):
            target = a / f"tamper-{index}"
            shutil.copytree(PACKAGE, target)
            (target / relative).write_bytes(payload)
            controls[name] = refused(lambda p=target: inspect_execution_bundle(p))

    train = safe_load((PACKAGE / "train.safetensors").read_bytes())
    heldout = {role: load_prediction_request(PACKAGE / "heldout" / role / "request") for role in ("validation", "calibration", "test")}
    heldout_receipts = [set(metadata["record_receipts"]) for metadata, _ in heldout.values()]
    train_receipts = set(persistent["train_record_receipts"])
    all_paths = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob("*") if p.is_file()}
    checks = {
        "self_contained_and_relocatable": persistent["status"]["self_contained"] is True and relocation["bundle_id"] == persistent["bundle_id"],
        "byte_deterministic_bundle": deterministic,
        "exact_model_recipe_loss_lineage": all(persistent[k] for k in ("binding_id", "compiled_recipe_id", "initialized_checkpoint_sha256", "loss_config_sha256")),
        "exact_dataset_batch_lineage": all(persistent[k] for k in ("onboarding_id", "mapping_id", "dataset_id", "target_id", "batch_id")),
        "train_role_only_tensors": all(k.startswith(("input__", "target__")) for k in train) and len(train) == 27,
        "three_train_receipts_exact": len(train_receipts) == persistent["train_rows"] == 3,
        "heldout_receipts_disjoint_from_train": all(not train_receipts & receipts for receipts in heldout_receipts),
        "heldout_requests_are_input_only": all(all("target" not in key.lower() for key in tensors) for _, tensors in heldout.values()),
        "no_heldout_targets_or_raw_records_packaged": "targets.safetensors" not in {Path(p).name for p in all_paths} and "records.jsonl" not in {Path(p).name for p in all_paths},
        "confirmation_required_and_absent": persistent["confirmation"]["required"] is True and persistent["confirmation"]["received"] is False,
        "bundle_is_not_launchable": persistent["lifecycle"]["launchable"] is False and persistent["status"]["launchable"] is False,
        "all_lineage_and_tamper_controls_refused": all(controls.values()),
        "zero_training_rows_consumed": persistent["status"]["dataset_rows_consumed_for_training"] == 0,
        "zero_optimizer_steps": persistent["status"]["optimizer_steps"] == 0,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.execution-bundle-evidence.v1",
        "status": "pass",
        "seal_gate": 2,
        "seal_gate_closed": True,
        "bundle_id": persistent["bundle_id"],
        "compiled_recipe_id": persistent["compiled_recipe_id"],
        "binding_id": persistent["binding_id"],
        "onboarding_id": persistent["onboarding_id"],
        "batch_id": persistent["batch_id"],
        "train_rows_packaged": persistent["train_rows"],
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
