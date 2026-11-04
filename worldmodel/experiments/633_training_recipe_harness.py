#!/usr/bin/env python3
"""Gate-1 strict body-conditioned training recipe audit."""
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

from src.body_conditioned_training_binding import inspect_body_conditioned_training_binding  # noqa: E402
from src.body_conditioned_training_recipe import compile_training_recipe, inspect_training_recipe  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


CONFIG = ROOT / "examples/round633_training_execution/recipe.json"
PACKAGE = ROOT / "packages/round-633-body-conditioned-training-recipe"
BINDING = ROOT / "packages/round-631-body-conditioned-pytorch-binding"
LOSS = ROOT / "examples/round632_graph_dataset/loss.json"


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def variant(path: Path, update: Callable[[dict[str, Any]], None]) -> None:
    value = json.loads(CONFIG.read_text(encoding="utf-8"))
    update(value)
    path.write_text(json.dumps(value), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    persistent = inspect_training_recipe(PACKAGE)
    binding = inspect_body_conditioned_training_binding(BINDING)
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-recipe-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round633-recipe-b-") as br:
        a, b = Path(ar), Path(br)
        left = compile_training_recipe(CONFIG, a / "recipe")
        right = compile_training_recipe(CONFIG, b / "recipe")
        deterministic = left["compiled_recipe_id"] == right["compiled_recipe_id"] == persistent["compiled_recipe_id"] and all((a / "recipe" / p.name).read_bytes() == (b / "recipe" / p.name).read_bytes() == (PACKAGE / p.name).read_bytes() for p in (a / "recipe").iterdir())
        cases = {
            "unknown_field_refused": lambda v: v.update({"trainer_source": "custom.py"}),
            "optimizer_substitution_refused": lambda v: v["optimizer"].update({"id": "sgd"}),
            "negative_learning_rate_refused": lambda v: v["optimizer"].update({"learning_rate": -1.0}),
            "invalid_schedule_refused": lambda v: v["schedule"].update({"warmup_steps": 10000}),
            "selection_metric_change_refused": lambda v: v["selection"].update({"metric": "test_loss"}),
            "calibration_role_change_refused": lambda v: v["calibration"].update({"role": "test"}),
            "reusable_test_refused": lambda v: v["final_test"].update({"single_use": False}),
            "non_atomic_checkpoint_refused": lambda v: v["checkpoint"].update({"atomic": False}),
            "authority_escalation_refused": lambda v: v["authority"].update({"training_executed": True}),
            "loss_term_removal_refused": lambda v: v["loss"]["terms"].pop("position_mse"),
            "checkpoint_identity_change_refused": lambda v: v["model"].update({"initialized_checkpoint_sha256": "0" * 64}),
        }
        for index, (name, update) in enumerate(cases.items()):
            path = a / f"case-{index}.json"
            variant(path, update)
            controls[name] = refused(lambda p=path, i=index: compile_training_recipe(p, a / f"case-out-{i}"))
        tampered = a / "tampered"
        shutil.copytree(PACKAGE, tampered)
        (tampered / "compiled_recipe.json").write_bytes(b"{}\n")
        controls["compiled_package_tamper_refused"] = refused(lambda: inspect_training_recipe(tampered))

    checks = {
        "configuration_only_compilation": persistent["status"]["configuration_only"] is True,
        "exact_initialized_model_binding": persistent["model"]["binding_id"] == binding["binding_id"] and persistent["model"]["initialized_checkpoint_sha256"] == binding["checkpoint_sha256"],
        "exact_loss_configuration_binding": persistent["loss"]["config_sha256"] == hashlib.sha256(LOSS.read_bytes()).hexdigest(),
        "nine_scientific_loss_terms": len(persistent["loss"]["terms"]) == 9,
        "adamw_and_schedule_frozen": persistent["optimizer"]["id"] == "adamw" and persistent["schedule"]["total_optimizer_steps"] == 10000,
        "deterministic_batching_frozen": persistent["batching"] == {"microbatch_rows": 32, "gradient_accumulation_steps": 4, "shuffle": True, "drop_last": False},
        "validation_selection_only": persistent["selection"]["role"] == "validation" and persistent["selection"]["targets_exposed"] is False,
        "calibration_after_selection_only": persistent["calibration"]["after_selection_only"] is True and persistent["calibration"]["may_change_model_weights"] is False,
        "single_use_final_test": persistent["final_test"]["single_use"] is True and persistent["final_test"]["may_change_selection"] is False,
        "non_authorized_export": persistent["export"]["hardware_authority_granted"] is False and persistent["export"]["optimizer_state_included"] is False,
        "byte_deterministic_package": deterministic,
        "all_semantic_and_tamper_controls_refused": all(controls.values()),
        "zero_training_rows_consumed": persistent["status"]["dataset_rows_consumed_for_training"] == 0,
        "zero_optimizer_steps": persistent["status"]["optimizer_steps"] == 0,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round633.training-recipe-evidence.v1",
        "status": "pass",
        "seal_gate": 1,
        "seal_gate_closed": True,
        "compiled_recipe_id": persistent["compiled_recipe_id"],
        "binding_id": binding["binding_id"],
        "initialized_checkpoint_sha256": binding["checkpoint_sha256"],
        "loss_config_sha256": hashlib.sha256(LOSS.read_bytes()).hexdigest(),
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
