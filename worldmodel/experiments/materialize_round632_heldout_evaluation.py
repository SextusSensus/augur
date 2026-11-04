#!/usr/bin/env python3
"""Materialize deterministic target-hidden held-out evaluation examples."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_heldout_evaluation import (  # noqa: E402
    HELD_OUT_ROLES,
    analytic_baseline_predictions,
    evaluate_submission,
    prepare_prediction_request,
    submit_predictions,
)


def materialize(output: Path) -> dict[str, object]:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    batch = ROOT / "packages/round-632-arm-graph-batches"
    result: dict[str, object] = {"roles": {}}
    for role in HELD_OUT_ROLES:
        request_dir = output / role / "request"
        submission_dir = output / role / "submission"
        request = prepare_prediction_request(batch, role, request_dir)
        predictions = analytic_baseline_predictions(request_dir)
        submission = submit_predictions(request_dir, predictions, submission_dir)
        report = evaluate_submission(request_dir, submission_dir, batch, output / role / "metric-report.json")
        result["roles"][role] = {
            "request_id": request["request_id"],
            "submission_id": submission["submission_id"],
            "report_id": report["report_id"],
        }
    result["training_executed"] = False
    result["physical_execution_authorized"] = False
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(materialize(args.output), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
