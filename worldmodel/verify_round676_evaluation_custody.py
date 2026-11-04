from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CAMPAIGN_EVIDENCE_PATH = ROOT / "build-round676-training" / "completed-campaign-verification.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody-verification.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    campaign_evidence = json.loads(CAMPAIGN_EVIDENCE_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    expected_role_ids = {
        env_id: {
            role: [int(row["episode_id"]) for row in rows]
            for role, rows in task.items()
            if role != "development_train"
        }
        for env_id, task in roles["assignments"].items()
    }
    checks = {
        "eleven_models": len(custody["models"]) == 11,
        "three_primary_five_ablation_three_specialist": [sum(row["kind"] == kind for row in custody["models"]) for kind in ("primary", "ablation", "specialist")] == [3, 5, 3],
        "campaign_evidence_bound": campaign_evidence["passed"] and custody["training_campaign_evidence_id"] == campaign_evidence["evidence_id"],
        "terminal_checkpoints_fixed": custody["checkpoint_selection"] == "frozen terminal checkpoints only" and all(sha(ROOT / row["checkpoint_path"]) == row["checkpoint_sha256"] for row in custody["models"]),
        "terminal_results_fixed": all(sha(ROOT / row["terminal_result_path"]) == row["terminal_result_sha256"] for row in custody["models"]),
        "terminal_result_identities_exact": all(json.loads((ROOT / row["terminal_result_path"]).read_text(encoding="utf-8"))["result_id"] == row["result_id"] for row in custody["models"]),
        "verification_links_exact": all(campaign_evidence["run_verification_evidence_ids"][row["run_id"]] == row["verification_evidence_id"] for row in custody["models"]),
        "unique_parameters": len({row["parameter_hash"] for row in custody["models"]}) == 11,
        "three_sources_exact": len(custody["sources"]) == 3 and all(row["hdf5_sha256"] == row["expected_hdf5_sha256"] == sha(ROOT / row["hdf5_path"]) for row in custody["sources"].values()),
        "source_metadata_exact": all(row["metadata_sha256"] == row["role_inventory_metadata_sha256"] == sha(ROOT / row["metadata_path"]) for row in custody["sources"].values()),
        "role_commitment_bound": custody["role_commitment_id"] == roles["role_commitment_id"],
        "role_identities_exact": custody["role_episode_ids"] == expected_role_ids,
        "role_counts_exact": custody["calibration_episode_count"] == 30 and custody["protected_episode_count"] == 90,
        "role_counts_per_task_exact": all({role: len(ids) for role, ids in task.items()} == {"development_calibration": 10, "within_domain_test": 10, "stress_test": 10, "decision_test": 10} for task in custody["role_episode_ids"].values()),
        "roles_disjoint_per_task": all(len(set(sum(task.values(), []))) == sum(len(ids) for ids in task.values()) for task in custody["role_episode_ids"].values()),
        "round675_overlap_zero": custody["round675_overlap_count"] == roles["round675_overlap_count"] == 0,
        "normalization_fixed": sha(ROOT / custody["normalization_npz_path"]) == custody["normalization_npz_sha256"],
        "zero_open_state": custody["calibration_open_count"] == custody["protected_open_count"] == 0,
        "zero_inference_thresholds": custody["inference_performed"] is False and custody["thresholds_fitted"] is False,
        "model_selection_forbidden": custody["model_selection_allowed"] is False,
    }
    checks["custody_identity"] = custody["custody_id"] == canonical({key: value for key, value in custody.items() if key != "custody_id"})
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "evaluation_custody_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "custody_id": custody["custody_id"],
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Evaluation artifacts and roles are bound; values, inference, thresholds, capability, hardware, safety, and deployment remain unopened.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "custody_id", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
