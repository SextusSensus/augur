from __future__ import annotations

import base64
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_independent_evaluation_request import (  # noqa: E402
    EvaluationRequestError,
    canonical,
    compile_evaluation_request,
)


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    with tempfile.TemporaryDirectory(prefix="wm643-g7-") as temporary:
        root = Path(temporary)
        checkpoint_sha256 = hashlib.sha256(b"round643-complete-checkpoint").hexdigest()
        run = {
            "schema": "worldmodel.external-run-checkpoint-intake.v1",
            "status": "external_run_structurally_valid_unverified",
            "campaign_owner": "external-company",
            "checkpoint_sha256": checkpoint_sha256,
        }
        run["external_run_intake_id"] = hashlib.sha256(canonical(run)).hexdigest()
        run_path = root / "run-intake.json"
        run_path.write_bytes(canonical(run))

        case_ids = [
            "arm-a-contact-001",
            "arm-a-free-001",
            "arm-b-contact-001",
            "arm-b-obstacle-001",
        ]
        blind = {
            "schema": "worldmodel.external-blind-evaluation-reservation-receipt.v1",
            "status": "blind_reservation_verified_untrusted_external_signer",
            "evaluator_owner": "independent-lab",
            "case_ids": case_ids,
        }
        blind["blind_reservation_receipt_id"] = hashlib.sha256(canonical(blind)).hexdigest()
        blind_path = root / "blind-reservation.json"
        blind_path.write_bytes(canonical(blind))

        request = json.loads(
            (ROOT / "examples/round643_external_campaign/independent-evaluation-request.json").read_text(
                encoding="utf-8"
            )
        )
        request.update(
            {
                "external_run_intake_id": run["external_run_intake_id"],
                "blind_reservation_receipt_id": blind["blind_reservation_receipt_id"],
                "request_id": "round643-independent-evaluation-001",
                "evaluator_owner": "independent-lab",
                "requested_at_utc": "2026-08-19T14:00:00Z",
                "prediction_deadline_utc": "2026-08-20T14:00:00Z",
                "checkpoint_sha256": checkpoint_sha256,
                "case_ids": case_ids,
            }
        )
        request_path = root / "request.json"
        signature_path = root / "signature.json"
        private_key = Ed25519PrivateKey.from_private_bytes(
            hashlib.sha256(b"round643-independent-evaluator-development-key").digest()
        )
        public_key = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

        def write_signed(value: dict[str, object]) -> None:
            request_path.write_bytes(canonical(value))
            signature = {
                "schema": "worldmodel.external-independent-evaluation-request-signature.v1",
                "algorithm": "Ed25519",
                "key_id": "independent-lab-development-key",
                "key_owner": "independent-lab",
                "public_key_base64": base64.b64encode(public_key).decode(),
                "signature_base64": base64.b64encode(private_key.sign(request_path.read_bytes())).decode(),
                "signed_request_sha256": hashlib.sha256(request_path.read_bytes()).hexdigest(),
                "production_trusted": False,
            }
            signature_path.write_bytes(canonical(signature))

        def rejected(value: dict[str, object]) -> bool:
            write_signed(value)
            try:
                compile_evaluation_request(run_path, blind_path, request_path, signature_path)
            except (EvaluationRequestError, OSError, ValueError):
                return True
            return False

        write_signed(request)
        receipt = compile_evaluation_request(run_path, blind_path, request_path, signature_path)
        check(
            "request_signature_verified",
            receipt["status"] == "independent_evaluation_requested_untrusted_evaluator_key"
            and receipt["signature_verified"],
        )
        check("external_run_lineage_bound", receipt["external_run_intake_id"] == run["external_run_intake_id"])
        check(
            "blind_reservation_lineage_bound",
            receipt["blind_reservation_receipt_id"] == blind["blind_reservation_receipt_id"],
        )
        check(
            "checkpoint_and_blind_cases_bound",
            receipt["checkpoint_sha256"] == checkpoint_sha256 and receipt["case_ids"] == case_ids,
        )
        check(
            "prediction_surface_frozen",
            receipt["prediction_requirements"]["horizons"] == [1, 4, 8]
            and receipt["prediction_requirements"]["state_components"][-2:]
            == ["contact_state", "constraint_state"],
        )
        check(
            "metric_families_frozen",
            receipt["metric_families"]
            == [
                "counterfactual_effect",
                "event_brier",
                "long_horizon_drift",
                "shift_robustness",
                "state_rmse",
                "uncertainty_calibration",
            ],
        )
        check(
            "thresholds_frozen",
            receipt["thresholds"]["maximum_state_rmse"] == 0.25
            and receipt["thresholds"]["minimum_calibrated_coverage"] == 0.9,
        )
        check(
            "prediction_before_opening_frozen",
            receipt["commitment_policy"]
            == {
                "prediction_commitment_required": True,
                "targets_open_after_commitment_only": True,
                "maximum_target_openings": 1,
                "post_opening_model_updates_permitted": False,
            },
        )
        check(
            "zero_target_and_metric_claims",
            receipt["target_openings"] == 0
            and not receipt["metrics_computed"]
            and not receipt["actual_external_evaluation_performed"],
        )
        check(
            "zero_update_and_physical_authority",
            receipt["model_updates_performed"] == 0
            and not receipt["hardware_dispatch_performed"]
            and not receipt["physical_execution_authorized"],
        )
        check(
            "deterministic_receipt",
            compile_evaluation_request(run_path, blind_path, request_path, signature_path)[
                "evaluation_request_receipt_id"
            ]
            == receipt["evaluation_request_receipt_id"],
        )

        output_path = root / "receipt.json"
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "build_external_independent_evaluation_request.py"),
                "--run-intake",
                str(run_path),
                "--blind-reservation",
                str(blind_path),
                "--request",
                str(request_path),
                "--signature",
                str(signature_path),
                "--output",
                str(output_path),
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        check(
            "cli_relocation",
            completed.returncode == 0
            and json.loads(output_path.read_text(encoding="utf-8"))["evaluation_request_receipt_id"]
            == receipt["evaluation_request_receipt_id"],
        )

        changed = copy.deepcopy(request)
        changed["thresholds"]["minimum_calibrated_coverage"] = 1.01
        check("invalid_threshold_rejected", rejected(changed))
        changed = copy.deepcopy(request)
        changed["commitment_policy"]["post_opening_model_updates_permitted"] = True
        check("post_opening_update_rejected", rejected(changed))
        changed = copy.deepcopy(request)
        changed["external_run_intake_id"] = "0" * 64
        check("lineage_substitution_rejected", rejected(changed))
        write_signed(request)
        signature = json.loads(signature_path.read_text(encoding="utf-8"))
        signature["signature_base64"] = base64.b64encode(b"x" * 64).decode()
        signature_path.write_bytes(canonical(signature))
        try:
            compile_evaluation_request(run_path, blind_path, request_path, signature_path)
            signature_rejected = False
        except EvaluationRequestError:
            signature_rejected = True
        check("signature_tamper_rejected", signature_rejected)

        passed = sum(bool(item["passed"]) for item in checks)
        evidence = {
            "schema": "worldmodel.round643.external-independent-evaluation-request-evidence.v1",
            "round": 643,
            "gate": 7,
            "status": "pass" if passed == 16 else "fail",
            "checks": checks,
            "checks_passed": passed,
            "checks_total": 16,
            "evaluation_request_receipt_id": receipt["evaluation_request_receipt_id"],
            "external_run_intake_id": receipt["external_run_intake_id"],
            "blind_reservation_receipt_id": receipt["blind_reservation_receipt_id"],
            "checkpoint_sha256": receipt["checkpoint_sha256"],
            "prediction_commitment_created": False,
            "target_openings": 0,
            "metrics_computed": False,
            "actual_external_evaluation_performed": False,
            "model_updates_performed": 0,
            "hardware_dispatch_performed": False,
            "physical_execution_authorized": False,
        }
        evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
        (ROOT / "data/round-643-external-independent-evaluation-request-evidence.json").write_bytes(
            canonical(evidence)
        )
        if passed != 16:
            raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
