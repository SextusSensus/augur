from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
RUNS_DIR = ROOT / "build-round676-training" / "runs"
AUTH_DIR = ROOT / "build-round676-training" / "authorizations"
OUTPUT_PATH = ROOT / "build-round676-training" / "completed-campaign-verification.json"


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    run_ids = [row["id"] for row in campaign["runs"]]
    terminals = {
        run_id: json.loads((RUNS_DIR / run_id / "terminal-result.json").read_text(encoding="utf-8"))
        for run_id in run_ids
    }
    verifications = {
        run_id: json.loads((RUNS_DIR / run_id / "verification.json").read_text(encoding="utf-8"))
        for run_id in run_ids
    }
    authorizations = {
        run_id: json.loads((AUTH_DIR / f"{run_id}.json").read_text(encoding="utf-8"))
        for run_id in run_ids
    }
    consumptions = {
        run_id: json.loads((RUNS_DIR / run_id / "authorization-consumed.json").read_text(encoding="utf-8"))
        for run_id in run_ids
    }
    all_checkpoints = [row for terminal in terminals.values() for row in terminal["checkpoints"]]
    terminal_hashes = [terminal["terminal_parameter_hash"] for terminal in terminals.values()]
    result_ids = [terminal["result_id"] for terminal in terminals.values()]
    verification_ids = [verification["evidence_id"] for verification in verifications.values()]
    expected_campaign_hash = sha(CAMPAIGN_PATH)

    checks = {
        "run_set_exact": sorted(path.name for path in RUNS_DIR.iterdir() if path.is_dir()) == sorted(run_ids),
        "authorization_set_exact": sorted(path.stem for path in AUTH_DIR.glob("*.json") if path.name != "authorization-manifest.json") == sorted(run_ids),
        "all_run_verifications_passed": all(row["passed"] and row["checks_passed"] == row["checks_total"] == 23 for row in verifications.values()),
        "verification_result_links_exact": all(verifications[run_id]["result_id"] == terminals[run_id]["result_id"] for run_id in run_ids),
        "runs_exact": all(terminals[row["id"]]["run"] == row for row in campaign["runs"]),
        "optimizer_steps_exact": sum(row["steps_completed"] for row in terminals.values()) == campaign["total_optimizer_steps"] == 42000,
        "metric_rows_exact": sum(row["metric_rows"] for row in terminals.values()) == 42000,
        "checkpoint_count_exact": len(all_checkpoints) == campaign["expected_checkpoint_count"] == 42,
        "checkpoint_files_exist": all((RUNS_DIR / run_id / row["path"]).is_file() for run_id in run_ids for row in terminals[run_id]["checkpoints"]),
        "checkpoint_hashes_exact": all(sha(RUNS_DIR / run_id / row["path"]) == row["sha256"] for run_id in run_ids for row in terminals[run_id]["checkpoints"]),
        "terminal_checkpoints_fixed": all(terminals[run_id]["terminal_checkpoint"] == terminals[run_id]["checkpoints"][-1] for run_id in run_ids),
        "fresh_terminal_parameters_unique": len(set(terminal_hashes)) == len(run_ids),
        "result_ids_unique": len(set(result_ids)) == len(run_ids),
        "verification_ids_unique": len(set(verification_ids)) == len(run_ids),
        "authorizations_unmodified": all(not authorizations[run_id]["consumed"] and authorizations[run_id]["run"] == terminals[run_id]["run"] for run_id in run_ids),
        "authorizations_consumed_once": all(consumptions[run_id]["consumed"] and consumptions[run_id]["run"] == terminals[run_id]["run"] and consumptions[run_id]["consumption_id"] == terminals[run_id]["authorization_consumption_id"] for run_id in run_ids),
        "campaign_commitments_exact": all(authorizations[run_id]["campaign_sha256"] == expected_campaign_hash for run_id in run_ids),
        "candidate_commitments_exact": all(terminals[run_id]["ranking_candidate_construction_id"] == campaign["candidate_construction_id"] for run_id in run_ids),
        "old_state_never_imported": all(not terminal["round675_state_imported"] for terminal in terminals.values()),
        "calibration_never_opened": sum(terminal["calibration_open_count"] for terminal in terminals.values()) == 0,
        "protected_never_opened": sum(terminal["protected_open_count"] for terminal in terminals.values()) == 0,
        "no_hardware_authority": all(not terminal["hardware_or_deployment_authority"] for terminal in terminals.values()),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "completed_training_campaign_integrity",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "run_count": len(run_ids),
        "optimizer_steps": sum(row["steps_completed"] for row in terminals.values()),
        "metric_rows": sum(row["metric_rows"] for row in terminals.values()),
        "checkpoint_count": len(all_checkpoints),
        "run_result_ids": {run_id: terminals[run_id]["result_id"] for run_id in run_ids},
        "run_verification_evidence_ids": {run_id: verifications[run_id]["evidence_id"] for run_id in run_ids},
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "The frozen training campaign is complete and internally verified. Learned capability, calibration, protected evaluation, hardware, and deployment remain unproven.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUTPUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    summary_keys = ("passed", "checks_passed", "checks_total", "run_count", "optimizer_steps", "metric_rows", "checkpoint_count", "evidence_id")
    print(json.dumps({key: evidence[key] for key in summary_keys}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
