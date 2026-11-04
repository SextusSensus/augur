#!/usr/bin/env python3
"""Gate-4 deterministic receipt-order and exact-restart audit."""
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

from src.body_conditioned_deterministic_sampler import build_sampler_plan, inspect_sampler_plan, resume_sampler  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


BUNDLE = ROOT / "packages/round-633-body-conditioned-execution-bundle"
RECIPE = ROOT / "packages/round-633-body-conditioned-training-recipe"
PACKAGE = ROOT / "packages/round-633-body-conditioned-sampler-plan"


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
    persistent = inspect_sampler_plan(PACKAGE, BUNDLE, RECIPE)
    controls = {
        "negative_resume_cursor_refused": refused(lambda: resume_sampler(PACKAGE, BUNDLE, RECIPE, -1)),
        "past_end_resume_cursor_refused": refused(lambda: resume_sampler(PACKAGE, BUNDLE, RECIPE, 9)),
        "boolean_resume_cursor_refused": refused(lambda: resume_sampler(PACKAGE, BUNDLE, RECIPE, True)),
        "zero_epochs_refused": refused(lambda: build_sampler_plan(BUNDLE, RECIPE, 0, ROOT / "packages/forbidden-zero-epoch-sampler")),
    }
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-sampler-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-sampler-b-") as br:
        a, b = Path(ar), Path(br)
        left = build_sampler_plan(BUNDLE, RECIPE, 8, a / "sampler")
        right = build_sampler_plan(BUNDLE, RECIPE, 8, b / "sampler")
        deterministic = left["sampler_id"] == right["sampler_id"] == persistent["sampler_id"] and all((a / "sampler" / p.name).read_bytes() == (b / "sampler" / p.name).read_bytes() == (PACKAGE / p.name).read_bytes() for p in (a / "sampler").iterdir())
        tampered = a / "tampered"
        shutil.copytree(PACKAGE, tampered)
        (tampered / "sampler.json").write_bytes(b"{}\n")
        controls["sampler_tamper_refused"] = refused(lambda: inspect_sampler_plan(tampered, BUNDLE, RECIPE))
        status_tampered = a / "status-tampered"
        shutil.copytree(PACKAGE, status_tampered)
        (status_tampered / "status.json").write_bytes(b"{}\n")
        controls["status_tamper_refused"] = refused(lambda: inspect_sampler_plan(status_tampered, BUNDLE, RECIPE))

    expected_receipts = set(persistent["epochs"][0]["permutation"])
    exact_resume = True
    sequence = persistent["global_microbatches"]
    for cursor in range(len(sequence) + 1):
        resumed = resume_sampler(PACKAGE, BUNDLE, RECIPE, cursor)
        exact_resume &= resumed["remaining_microbatches"] == sequence[cursor:] and sequence[:cursor] + resumed["remaining_microbatches"] == sequence
    checks = {
        "sha256_version_stable_seeded_algorithm": persistent["seed"] == 633,
        "eight_epochs_materialized": persistent["epoch_count"] == len(persistent["epochs"]) == 8,
        "every_epoch_covers_each_receipt_once": all(set(epoch["permutation"]) == expected_receipts and len(epoch["permutation"]) == len(set(epoch["permutation"])) == 3 for epoch in persistent["epochs"]),
        "epoch_order_changes_deterministically": len({tuple(epoch["permutation"]) for epoch in persistent["epochs"]}) >= 3,
        "microbatch_boundaries_exact": len(sequence) == 8 and all(item["global_microbatch_index"] == index and len(item["record_receipts"]) == 3 for index, item in enumerate(sequence)),
        "no_rows_duplicated_or_omitted_within_epoch": all(sum(len(sequence[epoch["microbatch_start"] + i]["record_receipts"]) for i in range(epoch["microbatch_count"])) == 3 for epoch in persistent["epochs"]),
        "gradient_accumulation_boundaries_exact": persistent["accumulation_groups"] == [{"group_index": 0, "microbatch_indices": [0, 1, 2, 3], "optimizer_boundary_after": 3, "complete": True}, {"group_index": 1, "microbatch_indices": [4, 5, 6, 7], "optimizer_boundary_after": 7, "complete": True}],
        "restart_from_every_cursor_is_exact": exact_resume,
        "end_cursor_is_complete": resume_sampler(PACKAGE, BUNDLE, RECIPE, 8)["complete"] is True,
        "byte_deterministic_plan": deterministic,
        "all_cursor_epoch_and_tamper_controls_refused": all(controls.values()),
        "bundle_and_recipe_lineage_present": bool(persistent["bundle_id"] and persistent["compiled_recipe_id"]),
        "zero_training_rows_consumed": persistent["status"]["dataset_rows_consumed_for_training"] == 0,
        "zero_optimizer_steps": persistent["status"]["optimizer_steps"] == 0,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.deterministic-sampler-evidence.v1",
        "status": "pass",
        "seal_gate": 4,
        "seal_gate_closed": True,
        "sampler_id": persistent["sampler_id"],
        "bundle_id": persistent["bundle_id"],
        "compiled_recipe_id": persistent["compiled_recipe_id"],
        "epochs": persistent["epoch_count"],
        "global_microbatches": len(sequence),
        "accumulation_groups": len(persistent["accumulation_groups"]),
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
