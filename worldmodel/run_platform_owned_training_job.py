#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
INSTALLED_PYTHON = SCRIPT_DIR.parent / "share" / "worldmodel" / "python"
if (INSTALLED_PYTHON / "src").is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.platform_owned_training_job_runner import run_job


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a platform-owned physical-world-model training job.")
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--resume-checkpoint", type=Path)
    args = parser.parse_args()
    result = run_job(args.job, args.resume_checkpoint)
    payload = {"status": result["preflight"]["status"], "preflight_id": result["preflight"]["preflight_id"], "blockers": result["preflight"]["blockers"]}
    if "journal" in result:
        payload.update({"orchestration_status": result["journal"]["status"], "journal_id": result["journal"]["journal_id"], "next_stage": result["journal"]["next_stage"]})
    if "loop" in result:
        payload.update({"optimizer_steps_completed": result["loop"]["optimizer_steps_completed"], "checkpoint_writes": result["loop"]["checkpoint_writes"], "resumed_from_checkpoint_id": result["loop"]["resumed_from_checkpoint_id"], "evidence_classification": result["loop"]["evidence_classification"]})
    if "selection" in result:
        payload.update({"validation_evaluations": result["selection"]["candidate_count"], "selected_checkpoint_id": result["selection"]["selected_checkpoint_id"], "selected_checkpoint_sequence": result["selection"]["selected_checkpoint_sequence"], "early_stop_triggered": result["selection"]["early_stop_triggered"]})
    if "evaluation" in result:
        payload.update({"calibration_factor": result["evaluation"]["calibration"]["calibration_factor"], "test_open_count": result["evaluation"]["test_open_count"], "test_state_rmse": result["evaluation"]["metrics"]["test_state_rmse"], "test_event_brier": result["evaluation"]["metrics"]["test_event_brier"], "test_calibrated_coverage": result["evaluation"]["metrics"]["test_calibrated_coverage"], "evaluation_id": result["evaluation"]["evaluation_id"]})
    if "export" in result:
        payload.update({"export_id": result["export"]["export_id"], "signature_verified": result["signature_verified"], "readiness_status": result["export"]["readiness_status"], "terminal_status": result["terminal_status"]["status"], "terminal_status_id": result["terminal_status"]["terminal_status_id"]})
    if "audit" in result:
        payload.update({"audit_id": result["audit"]["audit_id"], "audit_checkpoint_count": result["audit"]["checkpoint_count"], "idempotent_replay_supported": result["audit"]["idempotent_replay_supported"]})
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
