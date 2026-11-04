from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody-verification.json"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    checks = {
        "ten_models": len(custody["models"]) == 10,
        "three_primary_four_ablation_three_specialist": [sum(x["kind"] == kind for x in custody["models"]) for kind in ["primary", "ablation", "specialist"]] == [3, 4, 3],
        "terminal_checkpoints_fixed": custody["checkpoint_selection"] == "frozen terminal checkpoints only" and all(sha(ROOT / x["checkpoint_path"]) == x["checkpoint_sha256"] for x in custody["models"]),
        "terminal_results_fixed": all(sha(ROOT / x["terminal_result_path"]) == x["terminal_result_sha256"] for x in custody["models"]),
        "unique_parameters": len({x["parameter_hash"] for x in custody["models"]}) == 10,
        "three_sources_exact": len(custody["sources"]) == 3 and all(x["hdf5_sha256"] == x["expected_hdf5_sha256"] == sha(ROOT / x["hdf5_path"]) for x in custody["sources"].values()),
        "role_counts_exact": custody["calibration_episode_count"] == 15 and custody["protected_episode_count"] == 45,
        "roles_disjoint_per_task": all(len(set(sum(task.values(), []))) == sum(len(x) for x in task.values()) for task in custody["role_episode_ids"].values()),
        "normalization_fixed": sha(ROOT / custody["normalization_npz_path"]) == custody["normalization_npz_sha256"],
        "zero_open_state": custody["calibration_open_count"] == custody["protected_open_count"] == 0,
        "zero_inference_thresholds": custody["inference_performed"] is False and custody["thresholds_fitted"] is False,
        "model_selection_forbidden": custody["model_selection_allowed"] is False,
    }
    identity_payload = {k: v for k, v in custody.items() if k != "custody_id"}
    checks["custody_identity"] = custody["custody_id"] == canonical(identity_payload)
    passed = all(checks.values())
    evidence = {
        "schema_version": 1, "round": 675, "gate": "evaluation_custody_verification",
        "passed": passed, "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "custody_id": custody["custody_id"], "calibration_open_count": 0, "protected_open_count": 0,
        "claim_boundary": "Evaluation artifacts and roles are bound; values, inference, thresholds, capability, hardware, and deployment remain unopened."
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["passed", "checks_passed", "checks_total", "custody_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
