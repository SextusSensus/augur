from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round676-evaluation" / "calibration-authorization.json"
AUTH_VERIFY_PATH = ROOT / "build-round676-evaluation" / "calibration-authorization-verification.json"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
RUNNER_PATH = ROOT / "calibrate_round676_once.py"
OUT_PATH = ROOT / "build-round676-evaluation" / "calibration-result-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def finite_tree(value: object) -> bool:
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, (float, np.floating)):
        return math.isfinite(float(value))
    return True


def main() -> None:
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    auth_verify = json.loads(AUTH_VERIFY_PATH.read_text(encoding="utf-8"))
    receipt = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))
    result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    expected_keys = [(task, episode) for task, rows in custody["role_episode_ids"].items() for episode in rows["development_calibration"]]
    observed_keys = [(row["task"], row["episode_id"]) for row in result["episode_commitments"]]
    expected_rank = min(10, math.ceil(11 * protocol["calibration"]["episode_block_conformal_level"]))
    threshold_checks = []
    for task, horizons in result["rollout_episode_scores"].items():
        for horizon, values in horizons.items():
            threshold_checks.append(len(values) == 10 and result["rollout_conformal_ranks"][task][horizon] == expected_rank and result["rollout_conformal_thresholds"][task][horizon] == sorted(values)[expected_rank - 1])
    min_temp = protocol["calibration"]["variance_temperature_min"]
    max_temp = protocol["calibration"]["variance_temperature_max"]
    clipping_checks = [result["variance_temperature"][task] == float(np.clip(raw, min_temp, max_temp)) for task, raw in result["variance_temperature_unclipped"].items()]
    commitment_checks = [set(row["arrays"]) == {"state", "action", "terminated", "truncated"} and all(isinstance(value, str) and len(value) == 64 for value in row["arrays"].values()) for row in result["episode_commitments"]]
    checks = {
        "authorization_verification_passed": auth_verify["passed"] and auth_verify["authorization_id"] == authorization["authorization_id"],
        "receipt_identity_exact": receipt["receipt_id"] == canonical({key: value for key, value in receipt.items() if key != "receipt_id"}),
        "receipt_bound_and_consumed_before_open": receipt["authorization_id"] == authorization["authorization_id"] and receipt["consumed"] is True and receipt["consumed_before_hdf5_group_open"] is True,
        "zero_retry": receipt["retry_authorized"] is False and result["retry_authorized"] is False,
        "result_identity_exact": result["calibration_id"] == canonical({key: value for key, value in result.items() if key != "calibration_id"}),
        "runner_protocol_custody_exact": result["runner_sha256"] == authorization["runner_sha256"] == sha(RUNNER_PATH) and result["protocol_sha256"] == authorization["protocol_sha256"] == sha(PROTOCOL_PATH) and result["custody_id"] == custody["custody_id"],
        "exact_thirty_calibration_keys": result["episode_count"] == len(observed_keys) == 30 and observed_keys == expected_keys and len(set(observed_keys)) == 30,
        "native_array_commitments_present": all(commitment_checks),
        "diagnostics_exact": len(result["diagnostic_rows"]) == 30 and [(row["task"], row["episode_id"]) for row in result["diagnostic_rows"]] == expected_keys,
        "conformal_thresholds_exact": len(threshold_checks) == 12 and all(threshold_checks),
        "variance_temperatures_exact": set(result["variance_temperature"]) == set(custody["role_episode_ids"]) and all(clipping_checks),
        "all_outputs_finite": result["all_outputs_finite"] is True and finite_tree(result),
        "no_model_or_checkpoint_selection": result["models_or_checkpoints_selected"] is False,
        "open_counts_exact": result["calibration_open_count"] == 30 and result["protected_open_count"] == receipt["protected_open_count"] == 0,
        "protected_authority_still_false": protocol["protected_open_authorized"] is False,
        "claim_boundary_noncapability": all(term in result["claim_boundary"].lower() for term in ("no protected result", "capability verdict", "physical execution authority")),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "calibration_result_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_id": authorization["authorization_id"],
        "receipt_id": receipt["receipt_id"],
        "calibration_id": result["calibration_id"],
        "calibration_open_count": 30,
        "protected_open_count": 0,
        "claim_boundary": "Calibration is verified; protected metrics, capability verdict, hardware, safety, deployment, and physical execution remain unproven and unauthorized.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "calibration_id", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
