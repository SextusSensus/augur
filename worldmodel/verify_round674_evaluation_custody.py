from __future__ import annotations

import hashlib
import json
from pathlib import Path

from safetensors import safe_open

from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
CUSTODY = ROOT / "data/round-674-evaluation-custody.json"
OUT = ROOT / "data/round-674-evaluation-custody-evidence.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    custody = json.loads(CUSTODY.read_text())
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    unsigned = dict(custody)
    custody_id = unsigned.pop("custody_id")
    check("custody_identity", custody_id == hashlib.sha256(canonical(unsigned)).hexdigest(), custody_id)
    check("schema_status", custody["schema"] == "worldmodel.round674.evaluation-custody.v1" and custody["status"] == "frozen-before-evaluator-implementation-or-target-access", custody["status"])
    references = ("campaign_evidence", "training_authorization", "architecture", "functional_rollout", "representation", "role_contract", "preregistration", "rollout_semantics", "evaluation_plan")
    check("source_custody", all(sha256(ROOT / custody[key]["path"]) == custody[key]["sha256"] for key in references), len(references))
    campaign = json.loads((ROOT / custody["campaign_evidence"]["path"]).read_text())
    check("campaign_complete", campaign["status"] == "pass" and campaign["training_complete"] is True and campaign["optimizer_steps_completed"] == 38000 and campaign["evidence_identity"] == custody["campaign_evidence"]["evidence_identity"], campaign["evidence_identity"])
    authorization = json.loads((ROOT / custody["training_authorization"]["path"]).read_text())
    models = custody["terminal_models"]
    check("model_inventory", set(models) == set(authorization["runs"]) and len(models) == custody["run_count"] == 11, len(models))
    model_custody = True
    checkpoint_identity = True
    tensor_inventory = True
    terminal_binding = True
    for run_id, item in models.items():
        for key in ("checkpoint", "manifest", "model", "run_result", "training_evidence"):
            model_custody &= sha256(ROOT / item[key]["path"]) == item[key]["sha256"]
        checkpoint = json.loads((ROOT / item["checkpoint"]["path"]).read_text())
        unsigned_checkpoint = dict(checkpoint)
        identity = unsigned_checkpoint.pop("checkpoint_id")
        checkpoint_identity &= identity == hashlib.sha256(canonical(unsigned_checkpoint)).hexdigest() == item["checkpoint_id"]
        result = json.loads((ROOT / item["run_result"]["path"]).read_text())
        evidence = json.loads((ROOT / item["training_evidence"]["path"]).read_text())
        terminal_binding &= result["terminal"] is True and result["last_checkpoint_id"] == identity and evidence["status"] == "pass" and evidence["terminal_checkpoint_id"] == identity
        with safe_open(str(ROOT / item["model"]["path"]), framework="pt", device="cpu") as tensors:
            names = list(tensors.keys())
            tensor_inventory &= len(names) > 0 and all(tensors.get_tensor(name).isfinite().all().item() for name in names)
    check("terminal_model_custody", model_custody, len(models) * 5)
    check("checkpoint_identity", checkpoint_identity, len(models))
    check("terminal_result_evidence_binding", terminal_binding, len(models))
    check("finite_tensor_inventory", tensor_inventory, len(models))
    check("role_groups", len(custody["primary_members"]) == 3 and len(custody["ablations"]) == 5 and len(custody["specialists"]) == 3 and set(custody["primary_members"] + custody["ablations"] + custody["specialists"]) == set(models), [3, 5, 3])
    preregistration = json.loads((ROOT / custody["preregistration"]["path"]).read_text())
    check("protected_order", custody["protected_order"] == preregistration["protected_order"], custody["protected_order"])
    check("zero_target_access", custody["development_calibration_open_count"] == 0 and all(value == 0 for value in custody["protected_open_counts"].values()) and custody["targets_opened"] is False, 0)
    check("freeze_rules", custody["checkpoint_selection_allowed"] is False and custody["weight_modification_allowed"] is False and custody["acceptance_rule_modification_allowed"] is False and custody["partial_metric_promotion_allowed"] is False, "frozen")
    check("authority_closed", custody["training_executed"] is False and custody["hardware_dispatch_performed"] is False and custody["deployment_approved"] is False and custody["physical_execution_authorized"] is False, "closed")

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round674.evaluation-custody-evidence.v1",
        "round": 674,
        "gate": 1,
        "status": "pass" if passed == len(checks) else "fail",
        "custody_path": "data/round-674-evaluation-custody.json",
        "custody_sha256": sha256(CUSTODY),
        "custody_id": custody_id,
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "terminal_model_count": len(models),
        "optimizer_steps_bound": 38000,
        "development_calibration_open_count": 0,
        "protected_target_open_count": 0,
        "model_inference_performed": False,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    OUT.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
