from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-669-history-conditioned-decision-learning-campaign-evidence.json"
RESULT = ROOT / "data/round-669-train-only-context-identification.json"
DATASET = ROOT / "data/round-669-train-only-context-identification.npz"
GATE1_ID = "b30c565271b9540e331de89af97a0f8912476657439d233d642e374d71a29ebb"
DATASET_SHA = "1e9db49f3978c8be05bcadacedc1ea93ad7b22b8ad60cb17f7ae797fffa1912d"
RECEIPT = "4db5b084401ec82fb5dcba528c6ff2d6ae4e540a646be8c9195194405f196f41"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    gate1 = json.loads(GATE1.read_text())
    result = json.loads(RESULT.read_text())
    checks = []

    def check(name: str, value: bool) -> None:
        checks.append({"name": name, "passed": bool(value)})

    gate_body = dict(gate1); gate_identity = gate_body.pop("evidence_identity")
    result_body = dict(result); receipt = result_body.pop("context_identification_receipt_id")
    with np.load(DATASET, allow_pickle=False) as archive:
        arrays = {name: archive[name] for name in archive.files}
    check("gate1_lineage_is_exact", gate_identity == GATE1_ID == hashlib.sha256(canonical(gate_body)).hexdigest())
    check("result_is_content_addressed", receipt == RECEIPT == hashlib.sha256(canonical(result_body)).hexdigest())
    check("dataset_is_exact", sha(DATASET) == DATASET_SHA and result["dataset"]["bytes"] == DATASET.stat().st_size)
    check("dataset_arrays_are_complete", set(arrays) == {"initial_state", "history", "friction", "regime", "episode_seed", "fold"})
    check("episode_and_history_shapes_are_exact", arrays["initial_state"].shape == (120, 7) and arrays["history"].shape == (120, 16, 18))
    check("three_balanced_regimes_are_present", np.bincount(arrays["regime"]).tolist() == [40, 40, 40])
    check("five_grouped_folds_are_balanced", np.bincount(arrays["fold"]).tolist() == [24, 24, 24, 24, 24])
    check("all_values_are_finite", all(np.isfinite(value).all() for value in arrays.values()))
    check("state_only_is_near_chance", result["metrics"]["0"]["balanced_accuracy"] < .40)
    check("four_step_history_identifies_regime", result["metrics"]["4"]["balanced_accuracy"] >= .80)
    check("sixteen_step_history_identifies_regime", result["metrics"]["16"]["balanced_accuracy"] >= .80)
    check("history_improves_accuracy_by_thirty_points", result["metrics"]["16"]["balanced_accuracy"] - result["metrics"]["0"]["balanced_accuracy"] >= .30)
    check("history_friction_regression_is_accurate", result["metrics"]["16"]["friction_mae"] <= .15)
    check("all_five_qualification_criteria_pass", len(result["qualification_criteria"]) == 5 and all(result["qualification_criteria"].values()) and result["status"] == "qualified")
    check("no_protected_role_or_authority_exists", not any(result[name] for name in ("protected_roles_assigned", "protected_outcomes_materialized", "learned_claim_authorized", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")))
    before = {str(path): sha(path) for path in (GATE1, RESULT, DATASET)}
    with tempfile.TemporaryDirectory(prefix="wm669-g2-") as directory:
        root = Path(directory); dataset = root / DATASET.name; output = root / RESULT.name
        run = subprocess.run([sys.executable, str(ROOT / "run_history_context_identification.py"), "--dataset", str(dataset), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=120)
        check("full_collection_and_evaluation_replay_is_byte_identical", run.returncode == 0 and dataset.read_bytes() == DATASET.read_bytes() and output.read_bytes() == RESULT.read_bytes() and before == {str(path): sha(path) for path in (GATE1, RESULT, DATASET)})
    passed = sum(row["passed"] for row in checks)
    evidence = {
        "schema": "worldmodel.round669.train-only-context-identification-evidence.v1",
        "round": 669, "gate": 2, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "context_identification_receipt_id": RECEIPT,
        "episode_count": 120, "protected_roles_assigned": False,
        "protected_outcomes_materialized": False, "learned_claim_authorized": False,
        "hardware_dispatch_performed": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-669-train-only-context-identification-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
