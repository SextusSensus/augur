#!/usr/bin/env python3
"""Gate 1: platform-owned recurrent architecture contract and no-code boundary."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.builtin_physical_recurrent_architecture import (  # noqa: E402
    build_architecture, compile_architecture, inspect_architecture, load,
)
from src.contracts import ContractValidationError  # noqa: E402

SOURCE = ROOT / "examples/round640_builtin_architecture/architecture.json"
SEAL = ROOT / "data/round-639-packaging-regression-seal-evidence.json"
OBJECTIVE = ROOT / "packages/round-639-failure-directed-revision-objective/revision_objective.json"
ADAPTER = ROOT / "packages/round-639-revision-backend-adapter/revision_backend_adapter.json"


def reject(action: Callable[[], Any]) -> bool:
    try:
        action()
    except ContractValidationError:
        return True
    return False


def evidence_identity(value: dict[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw, seal, objective, adapter = load(SOURCE), load(SEAL), load(OBJECTIVE), load(ADAPTER)
    checks: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round640-gate1-") as directory:
        temporary = Path(directory)
        first = build_architecture(SOURCE, SEAL, OBJECTIVE, ADAPTER, temporary / "first")
        second = build_architecture(SOURCE, SEAL, OBJECTIVE, ADAPTER, temporary / "second")
        artifact = first["architecture"]
        checks["nominal_compilation"] = artifact["schema"] == "worldmodel.compiled-builtin-physical-recurrent-architecture.v1"
        checks["deterministic_identity"] = artifact == second["architecture"]
        relocated = temporary / "deep/nested/relocated"
        relocated.parent.mkdir(parents=True)
        shutil.copytree(temporary / "first", relocated)
        checks["deep_relocation"] = inspect_architecture(relocated, SOURCE, SEAL, OBJECTIVE, ADAPTER)["architecture"] == artifact
        inventory = artifact["parameter_inventory"]
        checks["exact_parameter_inventory"] = inventory["total_trainable_parameters"] == 539698 and sum([
            inventory["shared_parameters"], inventory["ensemble_parameters"]
        ]) == inventory["total_trainable_parameters"]
        checks["zero_user_callbacks"] = artifact["user_callback_count"] == 0 and len(artifact["platform_callbacks_implemented"]) == 5
        checks["no_execution_or_authority"] = all(artifact[key] in (False, 0) for key in [
            "training_calls", "optimizer_steps", "checkpoint_writes", "actual_training_executed",
            "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized",
        ])

        changed = copy.deepcopy(seal); changed["registered_tests_passed"] = 419
        checks["seal_substitution_rejected"] = reject(lambda: compile_architecture(raw, changed, objective, adapter))
        changed = copy.deepcopy(objective); changed["revision_objective_id"] = "0" * 64
        checks["objective_substitution_rejected"] = reject(lambda: compile_architecture(raw, seal, changed, adapter))
        changed = copy.deepcopy(adapter); changed["revision_backend_adapter_id"] = "0" * 64
        checks["adapter_substitution_rejected"] = reject(lambda: compile_architecture(raw, seal, objective, changed))
        changed = copy.deepcopy(raw); changed["dimensions"]["hidden_width"] = 64
        checks["dimension_change_rejected"] = reject(lambda: compile_architecture(changed, seal, objective, adapter))
        changed = copy.deepcopy(raw); changed["architecture"]["recurrent_core"] = "transformer"
        checks["topology_change_rejected"] = reject(lambda: compile_architecture(changed, seal, objective, adapter))
        changed = copy.deepcopy(raw); changed["physics"]["analytic_proposal_required"] = False
        checks["physics_removal_rejected"] = reject(lambda: compile_architecture(changed, seal, objective, adapter))
        changed = copy.deepcopy(raw); changed["outputs"].remove("aleatoric_log_scale")
        checks["output_omission_rejected"] = reject(lambda: compile_architecture(changed, seal, objective, adapter))
        changed = copy.deepcopy(raw); changed["authority"]["training_execution_permitted"] = True
        checks["training_authority_rejected"] = reject(lambda: compile_architecture(changed, seal, objective, adapter))
        (temporary / "first/builtin_architecture.json").write_text("{}")
        checks["artifact_tamper_rejected"] = reject(lambda: inspect_architecture(temporary / "first", SOURCE, SEAL, OBJECTIVE, ADAPTER))
        build_architecture(SOURCE, SEAL, OBJECTIVE, ADAPTER, temporary / "first")
        manifest = load(temporary / "first/artifact_manifest.json")
        manifest["files"]["builtin_architecture.json"] = "0" * 64
        (temporary / "first/artifact_manifest.json").write_text(json.dumps(manifest))
        checks["manifest_tamper_rejected"] = reject(lambda: inspect_architecture(temporary / "first", SOURCE, SEAL, OBJECTIVE, ADAPTER))

    if not all(checks.values()) or len(checks) != 16:
        raise AssertionError(f"Gate 1 differs: {checks}")
    result = {
        "schema": "worldmodel.round640.builtin-architecture-contract-evidence.v1",
        "status": "pass", "seal_gate": 1, "seal_gate_closed": True,
        "checks": checks, "checks_passed": len(checks), "checks_total": len(checks),
        "builtin_architecture_id": artifact["builtin_architecture_id"],
        "total_trainable_parameters": artifact["parameter_inventory"]["total_trainable_parameters"],
        "platform_callback_count": len(artifact["platform_callbacks_implemented"]),
        "user_callback_count": 0, "user_source_edits_required": False,
        "actual_training_executed": False, "optimizer_steps": 0, "checkpoint_writes": 0,
        "hardware_dispatch_performed": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = evidence_identity(result)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
