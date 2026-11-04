from __future__ import annotations

import json
from pathlib import Path

from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    path = root / "build-round709-taskwise-pareto-safe-correction/calibration-result.json"
    result = json.loads(path.read_text())
    source = json.loads((root / "build-round705-selective-multistep-training/training-result.json").read_text())
    source_verification = json.loads((root / "build-round705-selective-multistep-training/training-verification.json").read_text())
    target = json.loads((root / "data/round702-aggregated-multistep-targets/manifest.json").read_text())
    checks = {
        "identity": result.get("result_id") == canonical_id({k: v for k, v in result.items() if k != "result_id"}),
        "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round709_taskwise_pareto_safe_correction_preregistration.json"),
        "source_binding": result.get("source_training_result_id") == source["result_id"] and result.get("source_oof_sha256") == source["oof_prediction_sha256"],
        "source_verification": result.get("source_training_verification_id") == source_verification["evidence_id"] and source_verification.get("status") == "passed",
        "target_binding": result.get("target_manifest_id") == target["manifest_id"],
        "grid_frozen": result.get("grid") == {"minimum": 0.0, "maximum": 1.0, "points_per_axis": 21, "candidate_pairs": 441},
        "task_inventory": [row.get("task_index") for row in result.get("selections", [])] == [0, 1, 2],
        "sample_inventory": sum(row.get("sample_count", 0) for row in result.get("selections", [])) == 2808,
        "pareto_safe": result.get("all_tasks_training_pareto_safe") is True and all(row.get("improvement_count") == 3 and min(row.get("relative_improvements", [0])) > 0 for row in result.get("selections", [])),
        "strength_bounds": all(0 <= row.get("nonquaternion_strength", -1) <= 1 and 0 <= row.get("quaternion_strength", -1) <= 1 for row in result.get("selections", [])),
        "evaluation_unopened": result.get("evaluation_access_count") == 0,
        "protected_unopened": result.get("round684_access_count") == 0,
        "no_hardware": result.get("hardware_dispatch_count") == 0,
        "status": result.get("status") == "calibration_complete_evaluation_unopened",
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round709.taskwise-pareto-calibration-verification.v1", "round": 709, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "calibration_result_id": result["result_id"], "new_evaluation_authorized": all(checks.values()), "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    evidence["evidence_id"] = canonical_id(evidence)
    (path.parent / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
