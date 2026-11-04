from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization.json"
AUTH_VERIFY_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization-verification-attempt-2.json"
FAILED_AUTH_VERIFY_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization-verification.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
RUNNER_PATH = ROOT / "calibrate_round675_once.py"
OUT_PATH = ROOT / "build-round675-evaluation" / "calibration-result-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def finite_tree(value: object) -> bool:
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, (float, np.floating)):
        return math.isfinite(float(value))
    return True


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("calibration result verification is one-shot")
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    auth_verify = json.loads(AUTH_VERIFY_PATH.read_text(encoding="utf-8"))
    failed_auth_verify = json.loads(FAILED_AUTH_VERIFY_PATH.read_text(encoding="utf-8"))
    receipt = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))
    result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    receipt_payload = {key: value for key, value in receipt.items() if key != "receipt_id"}
    result_payload = {key: value for key, value in result.items() if key != "calibration_id"}
    expected_keys = [(task, episode) for task, rows in custody["role_episode_ids"].items() for episode in rows["development_calibration"]]
    observed_keys = [(row["task"], row["episode_id"]) for row in result["episode_commitments"]]
    expected_rank = min(5, math.ceil((5 + 1) * protocol["calibration"]["episode_block_conformal_level"]))
    threshold_checks = []
    for task, horizons in result["rollout_episode_scores"].items():
        for horizon, values in horizons.items():
            threshold_checks.append(
                len(values) == 5
                and result["rollout_conformal_ranks"][task][horizon] == expected_rank
                and result["rollout_conformal_thresholds"][task][horizon] == sorted(values)[expected_rank - 1]
            )
    min_temp = protocol["calibration"]["variance_temperature_min"]
    max_temp = protocol["calibration"]["variance_temperature_max"]
    clipping_checks = [result["variance_temperature"][task] == float(np.clip(raw, min_temp, max_temp)) for task, raw in result["variance_temperature_unclipped"].items()]
    commitment_checks = [
        set(row["arrays"]) == {"state", "action", "terminated", "truncated"}
        and all(isinstance(value, str) and len(value) == 64 for value in row["arrays"].values())
        for row in result["episode_commitments"]
    ]
    checks = {
        "authorization_verification_passed": auth_verify["passed"] is True and auth_verify["authorization_id"] == authorization["authorization_id"],
        "failed_authorization_verifier_preserved": failed_auth_verify["passed"] is False and auth_verify["supersedes_failed_verification_evidence_id"] == failed_auth_verify["evidence_id"],
        "receipt_identity_exact": receipt["receipt_id"] == canonical(receipt_payload),
        "receipt_bound_and_consumed_before_open": receipt["authorization_id"] == authorization["authorization_id"] and receipt["consumed"] is True and receipt["consumed_before_hdf5_group_open"] is True,
        "zero_retry": receipt["retry_authorized"] is False and result["retry_authorized"] is False,
        "result_identity_exact": result["calibration_id"] == canonical(result_payload),
        "runner_protocol_custody_exact": result["runner_sha256"] == authorization["runner_sha256"] == sha(RUNNER_PATH) and result["protocol_sha256"] == authorization["protocol_sha256"] == sha(PROTOCOL_PATH) and result["custody_id"] == custody["custody_id"],
        "exact_fifteen_calibration_keys": result["episode_count"] == len(observed_keys) == 15 and observed_keys == expected_keys and len(set(observed_keys)) == 15,
        "native_array_commitments_present": all(commitment_checks),
        "diagnostics_exact": len(result["diagnostic_rows"]) == 15 and [(row["task"], row["episode_id"]) for row in result["diagnostic_rows"]] == expected_keys,
        "conformal_thresholds_exact": len(threshold_checks) == 12 and all(threshold_checks),
        "variance_temperatures_exact": set(result["variance_temperature"]) == set(custody["role_episode_ids"]) and all(clipping_checks),
        "all_outputs_finite": result["all_outputs_finite"] is True and finite_tree(result),
        "no_model_or_checkpoint_selection": result["models_or_checkpoints_selected"] is False,
        "open_counts_exact": result["calibration_open_count"] == 15 and result["protected_open_count"] == receipt["protected_open_count"] == 0,
        "protected_authority_still_false": protocol["protected_open_authorized"] is False,
        "claim_boundary_noncapability": all(term in result["claim_boundary"].lower() for term in ["no protected result", "capability verdict", "physical execution authority"]),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "calibration_result_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_id": authorization["authorization_id"],
        "receipt_id": receipt["receipt_id"],
        "calibration_id": result["calibration_id"],
        "calibration_open_count": 15,
        "protected_open_count": 0,
        "claim_boundary": "Calibration is verified; protected metrics, capability verdict, hardware, safety, deployment, and physical execution remain unproven and unauthorized.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ["passed", "checks_passed", "checks_total", "calibration_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
