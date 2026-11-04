from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RESULT_PATH = ROOT / "build-round676-evaluation" / "evaluator-preflight.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "evaluator-preflight-verification.json"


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
    result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    train_ids = {env_id: {int(row["episode_id"]) for row in task["development_train"]} for env_id, task in roles["assignments"].items()}
    held_out_ids = {env_id: {int(row["episode_id"]) for role, rows in task.items() if role != "development_train" for row in rows} for env_id, task in roles["assignments"].items()}
    checks = {
        "result_passed_all_checks": result["passed"] and result["checks_passed"] == result["checks_total"] == 22 and all(result["checks"].values()),
        "result_identity": result["evidence_id"] == canonical({key: value for key, value in result.items() if key != "evidence_id"}),
        "protocol_bound": result["protocol_sha256"] == sha(PROTOCOL_PATH),
        "evaluator_bound": result["evaluator_sha256"] == protocol["evaluator_implementation_sha256"] == sha(ROOT / protocol["evaluator_implementation"]),
        "custody_bound": result["custody_id"] == custody["custody_id"] == protocol["custody_id"],
        "cuda_used": result["device"] == "cuda",
        "all_models_loaded": result["model_count"] == len(custody["models"]) == 11,
        "probe_tasks_exact": set(result["development_probe_episode_ids"]) == set(train_ids),
        "probe_ids_are_train": all(episode_id in train_ids[env_id] for env_id, episode_id in result["development_probe_episode_ids"].items()),
        "probe_ids_not_held_out": all(episode_id not in held_out_ids[env_id] for env_id, episode_id in result["development_probe_episode_ids"].items()),
        "rollout_tasks_exercised": set(result["rollout_window_counts"]) == set(train_ids) and all(count > 0 for count in result["rollout_window_counts"].values()),
        "probabilistic_tasks_exercised": set(result["probabilistic_step_counts"]) == set(train_ids) and all(count > 0 for count in result["probabilistic_step_counts"].values()),
        "action_tasks_exercised": set(result["action_identification_trial_counts"]) == set(train_ids) and all(count > 0 for count in result["action_identification_trial_counts"].values()),
        "no_optimizer_or_training": result["optimizer_created"] is False and result["optimizer_steps"] == 0,
        "no_hdf5_open": result["hdf5_episode_groups_opened"] == 0,
        "held_out_closed": result["calibration_open_count"] == result["protected_open_count"] == 0,
        "no_threshold_or_acceptance_fit": result["thresholds_fitted"] is False and result["acceptance_values_computed"] is False,
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "development_only_evaluator_preflight_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "preflight_evidence_id": result["evidence_id"],
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Independent evidence-integrity verification only; calibration and protected values remain unopened and capability remains unproven.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "preflight_evidence_id", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
