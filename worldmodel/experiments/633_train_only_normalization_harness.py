#!/usr/bin/env python3
"""Gate-3 train-only, physics-aware normalization audit."""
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
from safetensors.torch import load as safe_load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_train_normalization import build_train_normalization, inspect_train_normalization  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


BUNDLE = ROOT / "packages/round-633-body-conditioned-execution-bundle"
PACKAGE = ROOT / "packages/round-633-body-conditioned-train-normalization"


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
    persistent = inspect_train_normalization(PACKAGE, BUNDLE)
    stats = safe_load((PACKAGE / "statistics.safetensors").read_bytes())
    train = safe_load((BUNDLE / "train.safetensors").read_bytes())
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-normalization-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-normalization-b-") as br:
        a, b = Path(ar), Path(br)
        left = build_train_normalization(BUNDLE, a / "normalization")
        right = build_train_normalization(BUNDLE, b / "normalization")
        deterministic = left["normalization_id"] == right["normalization_id"] == persistent["normalization_id"] and all((a / "normalization" / p.name).read_bytes() == (b / "normalization" / p.name).read_bytes() == (PACKAGE / p.name).read_bytes() for p in (a / "normalization").iterdir())
        attacks = {
            "statistics_tamper_refused": ("statistics.safetensors", b"tampered"),
            "metadata_tamper_refused": ("normalization.json", b"{}\n"),
            "status_tamper_refused": ("status.json", b"{}\n"),
        }
        for index, (name, (relative, payload)) in enumerate(attacks.items()):
            target = a / f"tamper-{index}"
            shutil.copytree(PACKAGE, target)
            (target / relative).write_bytes(payload)
            controls[name] = refused(lambda p=target: inspect_train_normalization(p, BUNDLE))

    protected = {
        "body": list(range(3, 7)) + list(range(20, 24)),
        "relation": list(range(3, 7)),
        "joint": list(range(0, 3)),
        "contact": list(range(3, 6)),
        "analytic_next_body": list(range(3, 7)),
    }
    protected_ok = all(not bool(stats[field + "__normalize_mask"][index]) for field, indices in protected.items() for index in indices)
    constant_ok = all(bool(torch.all(stats[field + "__scale"][stats[field + "__constant_mask"]] == 1)) and not bool(stats[field + "__normalize_mask"][stats[field + "__constant_mask"]].any()) for field in persistent["fields"])
    normalized_moments = True
    mask_names = {"body": "body_mask", "relation": "relation_mask", "joint": "joint_mask", "contact": "contact_mask", "goal": "goal_mask", "action": "action_mask", "analytic_next_body": "body_mask"}
    for field in persistent["fields"]:
        values = train["input__" + field].to(torch.float64)
        valid = torch.ones_like(values, dtype=torch.bool) if field == "duration_s" else train["input__" + mask_names[field]]
        if values.ndim == 3:
            valid = valid.unsqueeze(-1).expand_as(values)
        for index in torch.where(stats[field + "__normalize_mask"])[0].tolist():
            selected = values[..., index][valid[..., index]]
            z = (selected - stats[field + "__mean"][index]) / stats[field + "__scale"][index]
            normalized_moments &= abs(float(z.mean())) < 1e-10 and abs(float((z * z).mean()) - 1.0) < 1e-10
    metadata_text = (PACKAGE / "normalization.json").read_text(encoding="utf-8").lower()
    checks = {
        "eight_named_continuous_field_families": set(persistent["fields"]) == {"body", "relation", "joint", "contact", "goal", "action", "duration_s", "analytic_next_body"},
        "forty_typed_statistic_tensors": persistent["tensor_count"] == 40,
        "feature_names_and_units_complete": all(len(value["names"]) == len(value["units"]) == value["width"] for value in persistent["fields"].values()),
        "physics_manifolds_and_opaque_geometry_protected": protected_ok,
        "unused_action_goal_channels_protected": not bool(stats["action__normalize_mask"][3:].any()) and not bool(stats["goal__normalize_mask"][3:].any()),
        "padding_excluded_by_explicit_masks": bool(torch.all(stats["body__count"] == int(train["input__body_mask"].sum()))) and bool(torch.all(stats["contact__count"] == int(train["input__contact_mask"].sum()))),
        "zero_variance_uses_identity_scale": constant_ok,
        "normalized_dimensions_have_zero_mean_unit_population_variance": normalized_moments,
        "train_receipt_lineage_exact": persistent["train_rows"] == 3,
        "no_heldout_role_or_request_identity_in_statistics": all(token not in metadata_text for token in ("validation", "calibration", '"test"', "request_id")),
        "byte_deterministic_package": deterministic,
        "all_statistic_and_metadata_tampering_refused": all(controls.values()),
        "zero_heldout_rows_consumed": persistent["status"]["heldout_rows_consumed"] == 0,
        "zero_training_or_optimizer_steps": persistent["status"]["dataset_rows_consumed_for_training"] == persistent["status"]["optimizer_steps"] == 0 and persistent["status"]["training_executed"] is False,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.train-only-normalization-evidence.v1",
        "status": "pass",
        "seal_gate": 3,
        "seal_gate_closed": True,
        "normalization_id": persistent["normalization_id"],
        "bundle_id": persistent["bundle_id"],
        "batch_id": persistent["batch_id"],
        "train_rows": persistent["train_rows"],
        "statistic_tensors": persistent["tensor_count"],
        "controls": controls,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "actual_training_executed": False,
        "dataset_rows_consumed_for_training": 0,
        "heldout_rows_consumed": 0,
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
