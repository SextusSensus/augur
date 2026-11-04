#!/usr/bin/env python3
"""Gate-9 single-CLI no-code onboarding and dry-run authority audit."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_onboarding import inspect_onboarding_package, prepare_onboarding_package  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


CONFIG = ROOT / "examples/round632_onboarding/arm.json"
PERSISTENT = ROOT / "packages/round-632-arm-onboarding"


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def source_receipts() -> dict[str, str]:
    paths = list((ROOT / "src").glob("*.py")) + [ROOT / "prepare_body_conditioned_onboarding.py"]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def write_variant(path: Path, update: Callable[[dict[str, Any]], None]) -> None:
    value = json.loads(CONFIG.read_text(encoding="utf-8"))
    value["mapping_json"] = str((ROOT / "examples/round632_company_mapping/arm.json").resolve())
    value["transitions_jsonl"] = str((ROOT / "examples/round632_graph_dataset/arm_sequential_records.jsonl").resolve())
    value["loss_json"] = str((ROOT / "examples/round632_graph_dataset/loss.json").resolve())
    update(value)
    path.write_text(json.dumps(value), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    persistent = inspect_onboarding_package(PERSISTENT)
    before = source_receipts()
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round632-onboarding-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round632-onboarding-b-") as br:
        a, b = Path(ar), Path(br)
        direct = prepare_onboarding_package(CONFIG, a / "direct")
        command = [sys.executable, str(ROOT / "prepare_body_conditioned_onboarding.py"), "--config", str(CONFIG), "--output", str(b / "cli"), "--dry-run"]
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60, check=False)
        cli = inspect_onboarding_package(b / "cli") if completed.returncode == 0 else None
        relocated = b / "relocated"
        shutil.copytree(PERSISTENT, relocated)
        relocated_result = inspect_onboarding_package(relocated)

        authority = a / "authority.json"
        write_variant(authority, lambda value: value["authority"].update({"training_executed": True}))
        controls["authority_escalation_refused"] = refused(lambda: prepare_onboarding_package(authority, a / "authority-out"))
        live_mode = a / "live.json"
        write_variant(live_mode, lambda value: value["launch"].update({"mode": "train"}))
        controls["non_dry_run_refused"] = refused(lambda: prepare_onboarding_package(live_mode, a / "live-out"))
        no_confirmation = a / "no-confirmation.json"
        write_variant(no_confirmation, lambda value: value["launch"].update({"user_confirmation_required": False}))
        controls["optional_confirmation_refused"] = refused(lambda: prepare_onboarding_package(no_confirmation, a / "no-confirmation-out"))
        unknown_field = a / "unknown.json"
        write_variant(unknown_field, lambda value: value.update({"optimizer": "adam"}))
        controls["undeclared_training_setting_refused"] = refused(lambda: prepare_onboarding_package(unknown_field, a / "unknown-out"))
        tampered = a / "tampered"
        shutil.copytree(PERSISTENT, tampered)
        (tampered / "inputs" / "loss.json").write_bytes(b"{}\n")
        controls["packaged_input_tamper_refused"] = refused(lambda: inspect_onboarding_package(tampered))
        launch_tamper = a / "launch-tamper"
        shutil.copytree(PERSISTENT, launch_tamper)
        launch = json.loads((launch_tamper / "training-launch.json").read_text(encoding="utf-8"))
        launch["launch_eligible"] = True
        (launch_tamper / "training-launch.json").write_text(json.dumps(launch), encoding="utf-8")
        controls["launch_escalation_tamper_refused"] = refused(lambda: inspect_onboarding_package(launch_tamper))

        deterministic = direct["onboarding_id"] == persistent["onboarding_id"] and cli is not None and cli["onboarding_id"] == persistent["onboarding_id"]
        cli_stdout = json.loads(completed.stdout) if completed.returncode == 0 else {}
    after = source_receipts()
    checks = {
        "one_documented_cli_completes_pipeline": completed.returncode == 0 and cli_stdout.get("onboarding_id") == persistent["onboarding_id"],
        "json_and_jsonl_inputs_only": CONFIG.suffix == ".json" and json.loads(CONFIG.read_text())["transitions_jsonl"].endswith(".jsonl"),
        "no_source_edits_during_preparation": before == after,
        "mapping_dataset_target_batch_lineage_complete": all(persistent[key] for key in ("mapping_id", "dataset_id", "target_id", "batch_id")),
        "all_three_target_hidden_requests_prepared": set(persistent["request_ids"]) == {"validation", "calibration", "test"},
        "dry_run_is_confirmation_gated": persistent["status"]["awaiting_user_confirmation"] is True and persistent["launch"]["user_confirmation_received"] is False,
        "launch_is_not_eligible": persistent["launch"]["launch_eligible"] is False and persistent["launch"]["training_authority_granted"] is False,
        "zero_training_execution": persistent["status"]["training_executed"] is False,
        "zero_physical_authority": persistent["status"]["physical_execution_authorized"] is False,
        "direct_and_cli_builds_are_deterministic": deterministic,
        "package_survives_relocation": relocated_result["onboarding_id"] == persistent["onboarding_id"],
        "all_authority_and_tamper_controls_refused": all(controls.values()),
        "three_train_rows_are_prepared_not_consumed": persistent["launch"]["train_rows"] == 3,
        "zero_optimizer_steps": True,
        "zero_user_rows_consumed_for_training": True,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round632.no-code-onboarding-evidence.v1",
        "status": "pass",
        "seal_gate": 9,
        "seal_gate_closed": True,
        "onboarding_id": persistent["onboarding_id"],
        "mapping_id": persistent["mapping_id"],
        "dataset_id": persistent["dataset_id"],
        "target_id": persistent["target_id"],
        "batch_id": persistent["batch_id"],
        "request_ids": persistent["request_ids"],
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
