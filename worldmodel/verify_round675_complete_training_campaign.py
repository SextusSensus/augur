from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
AUTH_MANIFEST_PATH = ROOT / "build-round675-training" / "authorization-manifest.json"
AUTH_VERIFY_PATH = ROOT / "build-round675-training" / "authorization-verification.json"
RUNS_DIR = ROOT / "build-round675-training" / "runs"
OUT_PATH = ROOT / "build-round675-training" / "complete-campaign-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    auth_manifest = json.loads(AUTH_MANIFEST_PATH.read_text(encoding="utf-8"))
    auth_verify = json.loads(AUTH_VERIFY_PATH.read_text(encoding="utf-8"))
    checks = {
        "authorization_verified": auth_verify["passed"] and auth_verify["authorization_manifest_id"] == auth_manifest["authorization_manifest_id"],
        "campaign_source_bound": auth_manifest["campaign_sha256"] == sha(CAMPAIGN_PATH),
        "ten_declared_runs": len(campaign["runs"]) == campaign["total_runs"] == 10,
        "declared_budget_39000": sum(x["steps"] for x in campaign["runs"]) == campaign["total_optimizer_steps"] == 39000,
    }
    result_ids = []
    parameter_hashes = []
    evidence_ids = []
    total_steps = 0
    total_metrics = 0
    total_checkpoints = 0
    for run in campaign["runs"]:
        run_dir = RUNS_DIR / run["id"]
        terminal = json.loads((run_dir / "terminal-result.json").read_text(encoding="utf-8"))
        verification = json.loads((run_dir / "verification.json").read_text(encoding="utf-8"))
        consumed = json.loads((run_dir / "authorization-consumed.json").read_text(encoding="utf-8"))
        metrics_path = run_dir / "metrics.jsonl"
        metric_rows = metrics_path.read_text(encoding="utf-8").splitlines()
        checks[f"{run['id']}_verified"] = verification["passed"] and verification["checks_passed"] == verification["checks_total"] == 15
        checks[f"{run['id']}_terminal_exact"] = terminal["run"] == run and terminal["steps_completed"] == run["steps"] and terminal["metric_rows"] == len(metric_rows) == run["steps"]
        checks[f"{run['id']}_receipt_consumed"] = consumed["consumed"] is True and terminal["authorization_consumption_id"] == consumed["consumption_id"]
        checks[f"{run['id']}_custody_closed"] = terminal["protected_open_count"] == 0 and terminal["round673_state_imported"] is False and terminal["hardware_or_deployment_authority"] is False
        checks[f"{run['id']}_terminal_checkpoint_fixed"] = terminal["terminal_checkpoint"]["step"] == run["steps"] and sha(run_dir / terminal["terminal_checkpoint"]["path"]) == terminal["terminal_checkpoint"]["sha256"]
        result_ids.append(terminal["result_id"])
        parameter_hashes.append(terminal["terminal_parameter_hash"])
        evidence_ids.append(verification["evidence_id"])
        total_steps += terminal["steps_completed"]
        total_metrics += terminal["metric_rows"]
        total_checkpoints += len(terminal["checkpoints"])
    checks["all_result_ids_unique"] = len(result_ids) == len(set(result_ids)) == 10
    checks["all_terminal_parameter_hashes_unique"] = len(parameter_hashes) == len(set(parameter_hashes)) == 10
    checks["all_run_evidence_ids_unique"] = len(evidence_ids) == len(set(evidence_ids)) == 10
    checks["aggregate_steps_exact"] = total_steps == 39000
    checks["aggregate_metric_rows_exact"] = total_metrics == 39000
    checks["aggregate_checkpoints_exact"] = total_checkpoints == 39
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "complete_fresh_training_campaign",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "completed_runs": 10,
        "completed_optimizer_steps": total_steps,
        "finite_metric_rows": total_metrics,
        "checkpoint_count": total_checkpoints,
        "terminal_parameter_hashes": parameter_hashes,
        "run_verification_evidence_ids": evidence_ids,
        "protected_open_count": 0,
        "capability_claim": "unproven_pending_one_use_calibration_and_protected_evaluation",
        "claim_boundary": "Fresh training is complete and auditable; generalization, decision competence, hardware safety, and deployment remain unproven."
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["passed", "checks_passed", "checks_total", "completed_runs", "completed_optimizer_steps", "finite_metric_rows", "checkpoint_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
