from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round674_evaluator import RolloutEvaluation, prediction_metrics
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
POLICY = ROOT / "specs/round674_gate2_evaluator_preflight.json"
OUT = ROOT / "data/round-674-evaluator-preflight-independent-evidence.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    policy = json.loads(POLICY.read_text())
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("schema_status", policy["schema"] == "worldmodel.round674.evaluator-preflight-policy.v1" and policy["status"] == "frozen-after-primary-preflight-before-calibration-open", policy["status"])
    for key in ("custody_evidence", "evaluator", "harness", "primary_evidence"):
        check(f"{key}_custody", sha256(ROOT / policy[key]["path"]) == policy[key]["sha256"], policy[key]["sha256"])
    custody = json.loads((ROOT / policy["custody_evidence"]["path"]).read_text())
    primary = json.loads((ROOT / policy["primary_evidence"]["path"]).read_text())
    check("custody_identity", custody["status"] == "pass" and custody["evidence_identity"] == policy["custody_evidence"]["evidence_identity"], custody["evidence_identity"])
    check("primary_identity", primary["status"] == "pass" and primary["evidence_identity"] == policy["primary_evidence"]["evidence_identity"], primary["evidence_identity"])
    check("matrix_counts", len(primary["primary_cells"]) == policy["requirements"]["primary_cells"] and len(primary["variant_cells"]) == policy["requirements"]["variant_cells"], [len(primary["primary_cells"]), len(primary["variant_cells"])])
    matrix = {(cell["task_id"], cell["horizon"], cell["mode"]) for cell in primary["primary_cells"]}
    expected = {(task, horizon, mode) for task in ("aloha-transfer-cube", "droid-instruction-conditioned", "panda-contact-push") for horizon in policy["requirements"]["horizons"] for mode in policy["requirements"]["modes"]}
    check("matrix_factorial", matrix == expected, len(matrix))
    check("all_primary_checks_pass", primary["checks_passed"] == primary["checks_total"] == 9 and all(item["passed"] for item in primary["checks"]), 9)
    shape = (1, 1, 32)
    predicted = np.zeros(shape, np.float32); target = np.zeros(shape, np.float32)
    predicted[0, 0, 0] = np.pi - 0.01; target[0, 0, 0] = -np.pi + 0.01
    mask = np.zeros(shape, bool); mask[0, 0, 0] = True
    synthetic = RolloutEvaluation("wrapped", 1, "closed_loop", "primary", predicted, target, np.ones(shape, np.float32), predicted.copy(), predicted.copy(), np.ones(shape, bool), mask, np.zeros(shape, bool), np.zeros(shape, np.float32), (0,))
    wrapped = prediction_metrics(synthetic, np.ones(32, np.float32))
    check("wrapped_metric_independent_witness", abs(wrapped["native_rmse"] - 0.02) < 1e-5 and wrapped["native_rmse"] < 0.1, wrapped["native_rmse"])
    effects = [cell["action_permutation_mean_absolute_effect"] for cell in primary["primary_cells"]]
    check("action_intervention_evidence", sum(value > 0 for value in effects) == 30 and max(effects) > 1e-6, max(effects))
    check("target_leakage_witness", next(item for item in primary["checks"] if item["name"] == "future_target_leakage_absent")["passed"], "prediction invariant")
    check("zero_open_state", policy["development_calibration_open_count"] == policy["protected_target_open_count"] == 0 and primary["development_calibration_open_count"] == primary["protected_target_open_count"] == 0, 0)
    check("freeze_state", primary["weights_modified"] is False and primary["checkpoint_selection_performed"] is False and policy["calibration_authorized"] is False, "closed")

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {"schema":"worldmodel.round674.evaluator-preflight-independent-evidence.v1","round":674,"gate":2,"status":"pass" if passed == len(checks) else "fail","policy_sha256":sha256(POLICY),"checks_passed":passed,"checks_total":len(checks),"checks":checks,"development_calibration_open_count":0,"protected_target_open_count":0,"calibration_authorized":False,"progress_change_allowed":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    OUT.write_bytes(canonical(evidence)); print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
