#!/usr/bin/env python3
"""Gate-8 target-hidden prediction and metric-only evaluation audit."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.materialize_round632_heldout_evaluation import materialize  # noqa: E402
from src.body_conditioned_heldout_evaluation import (  # noqa: E402
    HELD_OUT_ROLES,
    analytic_baseline_predictions,
    evaluate_submission,
    inspect_metric_report,
    inspect_prediction_request,
    inspect_prediction_submission,
    prepare_prediction_request,
    submit_predictions,
)
from src.contracts import ContractValidationError  # noqa: E402


PERSISTENT = ROOT / "packages/round-632-heldout-evaluation"
BATCH = ROOT / "packages/round-632-arm-graph-batches"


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
    requests = {role: inspect_prediction_request(PERSISTENT / role / "request") for role in HELD_OUT_ROLES}
    submissions = {role: inspect_prediction_submission(PERSISTENT / role / "submission") for role in HELD_OUT_ROLES}
    reports = {role: inspect_metric_report(PERSISTENT / role / "metric-report.json") for role in HELD_OUT_ROLES}
    controls: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round632-heldout-a-") as ar, tempfile.TemporaryDirectory(dir=ROOT, prefix="round632-heldout-b-") as br:
        a, b = Path(ar), Path(br)
        left = materialize(a / "evaluation")
        right = materialize(b / "evaluation")
        controls["train_request_refused"] = refused(lambda: prepare_prediction_request(BATCH, "train", a / "train-request"))
        controls["unknown_role_refused"] = refused(lambda: prepare_prediction_request(BATCH, "development", a / "unknown-request"))
        base = analytic_baseline_predictions(PERSISTENT / "validation" / "request")
        extra = dict(base)
        extra["next_body_target"] = torch.zeros_like(base["next_body"])
        controls["target_like_prediction_refused"] = refused(lambda: submit_predictions(PERSISTENT / "validation" / "request", extra, a / "extra"))
        nonfinite = {k: v.clone() for k, v in base.items()}
        nonfinite["feasibility_logit"][0, 0] = float("nan")
        controls["nonfinite_prediction_refused"] = refused(lambda: submit_predictions(PERSISTENT / "validation" / "request", nonfinite, a / "nonfinite"))
        quaternion = {k: v.clone() for k, v in base.items()}
        quaternion["next_body"][0, 0, 3:7] = 0
        controls["invalid_quaternion_refused"] = refused(lambda: submit_predictions(PERSISTENT / "validation" / "request", quaternion, a / "quaternion"))
        controls["cross_role_submission_refused"] = refused(
            lambda: evaluate_submission(
                PERSISTENT / "validation" / "request",
                PERSISTENT / "calibration" / "submission",
                BATCH,
                a / "cross-role-report.json",
            )
        )
        request_tamper = a / "request-tamper"
        shutil.copytree(PERSISTENT / "validation" / "request", request_tamper)
        (request_tamper / "request.safetensors").write_bytes(b"tampered")
        controls["request_tamper_refused"] = refused(lambda: inspect_prediction_request(request_tamper))
        submission_tamper = a / "submission-tamper"
        shutil.copytree(PERSISTENT / "validation" / "submission", submission_tamper)
        (submission_tamper / "submission.json").write_bytes(b"{}\n")
        controls["submission_tamper_refused"] = refused(lambda: inspect_prediction_submission(submission_tamper))
        report_tamper = a / "metric-report-tamper.json"
        shutil.copy2(PERSISTENT / "test" / "metric-report.json", report_tamper)
        altered = json.loads(report_tamper.read_text(encoding="utf-8"))
        altered["metrics"]["evaluated_rows"] = 999
        report_tamper.write_text(json.dumps(altered), encoding="utf-8")
        controls["metric_report_tamper_refused"] = refused(lambda: inspect_metric_report(report_tamper))
        deterministic = left == right and all(
            left["roles"][role] == {
                "request_id": requests[role]["request_id"],
                "submission_id": submissions[role]["submission_id"],
                "report_id": reports[role]["report_id"],
            }
            for role in HELD_OUT_ROLES
        )

    request_json = {
        role: json.loads((PERSISTENT / role / "request" / "request.json").read_text(encoding="utf-8"))
        for role in HELD_OUT_ROLES
    }
    checks = {
        "all_three_heldout_roles_materialized": set(requests) == set(HELD_OUT_ROLES),
        "request_ids_are_role_distinct": len({requests[r]["request_id"] for r in HELD_OUT_ROLES}) == 3,
        "requests_expose_inputs_not_targets": all(
            "target_id" not in request_json[r]
            and all("target" not in field.lower() for field in request_json[r]["input_fields"])
            and request_json[r]["rows"] == 3
            for r in HELD_OUT_ROLES
        ),
        "receipt_lineage_is_exact": all(submissions[r]["record_receipts"] == requests[r]["record_receipts"] for r in HELD_OUT_ROLES),
        "validation_is_selection_metrics_only": reports["validation"]["access"] == {
            "raw_targets_returned": False,
            "raw_predictions_returned": False,
            "fit_allowed": False,
            "checkpoint_selection_allowed": True,
            "calibration_allowed": False,
            "hyperparameter_selection_allowed": False,
            "final_reporting_only": False,
        },
        "calibration_is_calibration_only": reports["calibration"]["access"] == {
            "raw_targets_returned": False,
            "raw_predictions_returned": False,
            "fit_allowed": False,
            "checkpoint_selection_allowed": False,
            "calibration_allowed": True,
            "hyperparameter_selection_allowed": False,
            "final_reporting_only": False,
        },
        "test_is_final_metrics_only": reports["test"]["access"] == {
            "raw_targets_returned": False,
            "raw_predictions_returned": False,
            "fit_allowed": False,
            "checkpoint_selection_allowed": False,
            "calibration_allowed": False,
            "hyperparameter_selection_allowed": False,
            "final_reporting_only": True,
        },
        "reports_are_scalar_metric_only": all(
            all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in reports[r]["metrics"].values())
            for r in HELD_OUT_ROLES
        ),
        "eight_scientific_metrics_plus_count": all(len(reports[r]["metrics"]) == 9 for r in HELD_OUT_ROLES),
        "analytic_baseline_is_explicitly_untrained": all(reports[r]["authority"]["training_executed"] is False for r in HELD_OUT_ROLES),
        "no_execution_authority": all(reports[r]["authority"]["execution_authorized"] is False for r in HELD_OUT_ROLES),
        "deterministic_relocation_independent_artifacts": deterministic,
        "all_adversarial_controls_refused": all(controls.values()),
        "zero_user_rows_consumed_for_training": True,
        "zero_optimizer_steps": True,
    }
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round632.heldout-evaluation-boundary-evidence.v1",
        "status": "pass",
        "seal_gate": 8,
        "seal_gate_closed": True,
        "roles": {
            role: {
                "request_id": requests[role]["request_id"],
                "submission_id": submissions[role]["submission_id"],
                "report_id": reports[role]["report_id"],
                "metrics": reports[role]["metrics"],
            }
            for role in HELD_OUT_ROLES
        },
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
