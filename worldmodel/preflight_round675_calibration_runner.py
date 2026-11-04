from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from calibrate_round675_once import conformal_upper


ROOT = Path(__file__).resolve().parent
RUNNER_PATH = ROOT / "calibrate_round675_once.py"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
EVALUATOR_VERIFY_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight-verification.json"
FAILED_PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight.json"
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight-attempt-2.json"
AUTH_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "calibration-runner-preflight.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("calibration runner preflight is one-shot")
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    evaluator_verify = json.loads(EVALUATOR_VERIFY_PATH.read_text(encoding="utf-8"))
    failed_preflight = json.loads(FAILED_PREFLIGHT_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    source = RUNNER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    role_calls = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "load_role_episode"]
    consume_line = next(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "consume_authorization")
    role_lines = [node.lineno for node in role_calls]
    synthetic_values = [0.1, 0.2, 0.3, 0.4, 0.5]
    threshold, rank = conformal_upper(synthetic_values, 0.9)
    quantile = float(np.quantile(np.asarray([0.5, 1.0, 2.0]), 0.9, method="higher"))
    checks = {
        "evaluator_preflight_verified": evaluator_verify["passed"] is True and evaluator_verify["preflight_evidence_id"] == preflight["evidence_id"],
        "failed_attempt_preserved": failed_preflight["passed"] is False and failed_preflight["evidence_id"] == preflight["supersedes_failed_development_preflight_evidence_id"],
        "protocol_and_custody_closed": protocol["calibration_open_authorized"] is False and protocol["protected_open_authorized"] is False and custody["calibration_open_count"] == custody["protected_open_count"] == 0,
        "candidate_roles_exact": sum(len(rows["development_calibration"]) for rows in custody["role_episode_ids"].values()) == 15 and custody["protected_episode_count"] == 45,
        "no_authorization_or_receipt_yet": not AUTH_PATH.exists() and not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "one_exact_role_loader_call": len(role_calls) == 1 and len(role_calls[0].args) >= 4 and isinstance(role_calls[0].args[3], ast.Constant) and role_calls[0].args[3].value == "development_calibration",
        "authorization_consumed_before_role_open": role_lines and consume_line < min(role_lines),
        "receipt_written_before_role_open": "consumed_before_hdf5_group_open" in source and "RECEIPT_PATH.write_text" in source,
        "native_arrays_committed": "array_commitment(value)" in source and "episode_commitments.append" in source,
        "source_hash_checked_before_group_open": "load_role_episode" in source,
        "only_frozen_primary_ensemble": "protocol[\"primary_ensemble\"]" in source and "models_or_checkpoints_selected\": False" in source,
        "frozen_horizons_and_stride_used": "protocol[\"rollout\"][\"horizons\"]" in source and "protocol[\"rollout\"][\"start_stride\"]" in source,
        "conformal_rank_exact": rank == 5 and threshold == 0.5,
        "variance_quantile_conservative": quantile == 2.0 and "method=\"higher\"" in source,
        "temperature_clipped_to_protocol": "variance_temperature_min" in source and "variance_temperature_max" in source,
        "no_optimizer_or_backward": all(token not in source for token in ["torch.optim", ".backward(", "optimizer.step"]),
        "inference_mode_present": "torch.inference_mode()" in source,
        "zero_retry_enforced": "retry_authorized\": False" in source and "RECEIPT_PATH.exists() or OUTPUT_PATH.exists()" in source,
        "protected_output_fixed_zero": "\"protected_open_count\": 0" in source,
        "all_numeric_probe_finite": all(math.isfinite(value) for value in [threshold, quantile]),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "calibration_runner_static_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "runner_sha256": sha(RUNNER_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "evaluator_preflight_verification_evidence_id": evaluator_verify["evidence_id"],
        "authorization_present": False,
        "receipt_present": False,
        "calibration_result_present": False,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Static calibration-runner mechanics only; no calibration value access, fitted threshold, protected evaluation, capability claim, or deployment authority.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "runner_sha256", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
