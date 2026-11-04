from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import torch


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
AUTH_DIR = ROOT / "build-round676-training" / "authorizations"
RUNS_DIR = ROOT / "build-round676-training" / "runs"


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def finite_tree(value: object) -> bool:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    return False


def expected_schedule(run: dict, step: int) -> tuple[str, int]:
    if run["mode"] == "ranked_one_step_only":
        return "teacher_forced", 1
    schedule = [
        ("teacher_forced", 1),
        ("teacher_forced", 1),
        ("teacher_forced", 1),
        ("teacher_forced", 1),
        ("teacher_forced", 2),
        ("teacher_forced", 4),
        ("teacher_forced", 8),
        ("closed_loop", 2),
        ("closed_loop", 4),
        ("closed_loop", 8),
    ]
    return schedule[(step - 1) % len(schedule)]


def main(run_id: str) -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    expected_run = next(row for row in campaign["runs"] if row["id"] == run_id)
    authorization = json.loads((AUTH_DIR / f"{run_id}.json").read_text(encoding="utf-8"))
    run_dir = RUNS_DIR / run_id
    consumed = json.loads((run_dir / "authorization-consumed.json").read_text(encoding="utf-8"))
    terminal = json.loads((run_dir / "terminal-result.json").read_text(encoding="utf-8"))
    metrics_path = run_dir / "metrics.jsonl"
    metrics = [json.loads(line) for line in metrics_path.read_text(encoding="utf-8").splitlines()]

    ranked_components = {
        "matched_action_ranking",
        "matched_action_accuracy",
        "matched_action_mean_true_advantage",
    }
    schedule_exact = all(
        (row.get("mode"), row.get("horizon")) == expected_schedule(expected_run, row["step"])
        for row in metrics
    )
    ranking_fields_exact = all(
        row.get("ranking_enabled") is expected_run["ranking_enabled"]
        and (
            ranked_components.issubset(row.get("components", {}))
            and isinstance(row.get("ranking_candidate_index_sha256"), str)
            and len(row["ranking_candidate_index_sha256"]) == 64
            if expected_run["ranking_enabled"]
            else ranked_components.issubset(row.get("components", {}))
            and all(row["components"][name] == 0.0 for name in ranked_components)
            and row.get("ranking_candidate_index_sha256") is None
        )
        for row in metrics
    )
    checks = {
        "run_exact": terminal["run"] == expected_run == authorization["run"] == consumed["run"],
        "authorization_consumed_once": authorization["consumed"] is False
        and consumed["consumed"] is True
        and terminal["authorization_consumption_id"] == consumed["consumption_id"]
        and consumed["consumption_id"] == canonical({k: v for k, v in consumed.items() if k != "consumption_id"}),
        "campaign_authorization_exact": authorization["campaign_sha256"] == sha(CAMPAIGN_PATH),
        "steps_exact": terminal["steps_completed"] == terminal["metric_rows"] == len(metrics) == expected_run["steps"],
        "metric_steps_contiguous": [row["step"] for row in metrics] == list(range(1, expected_run["steps"] + 1)),
        "all_metrics_finite": all(finite_tree(row) for row in metrics),
        "metrics_commitment": terminal["metrics_sha256"] == sha(metrics_path),
        "schedule_exact": schedule_exact,
        "ranking_fields_exact": ranking_fields_exact,
        "candidate_construction_exact": terminal["ranking_candidate_construction_id"] == campaign["candidate_construction_id"],
        "parameter_changed": terminal["initial_parameter_hash"] != terminal["terminal_parameter_hash"],
        "calibration_closed": terminal["calibration_open_count"] == 0,
        "protected_closed": terminal["protected_open_count"] == 0,
        "old_state_excluded": terminal["round675_state_imported"] is False,
        "no_hardware_authority": terminal["hardware_or_deployment_authority"] is False,
    }
    expected_checkpoint_steps = list(range(1000, expected_run["steps"] + 1, 1000))
    if not expected_checkpoint_steps or expected_checkpoint_steps[-1] != expected_run["steps"]:
        expected_checkpoint_steps.append(expected_run["steps"])
    checks["checkpoint_steps_exact"] = [row["step"] for row in terminal["checkpoints"]] == expected_checkpoint_steps
    checks["checkpoint_hashes_exact"] = all(
        (run_dir / row["path"]).is_file() and sha(run_dir / row["path"]) == row["sha256"]
        for row in terminal["checkpoints"]
    )
    checks["terminal_checkpoint_declared"] = terminal["terminal_checkpoint"] == terminal["checkpoints"][-1]
    checkpoint = torch.load(run_dir / terminal["terminal_checkpoint"]["path"], map_location="cpu", weights_only=False)
    checks["terminal_checkpoint_exact"] = (
        checkpoint["round"] == 676
        and checkpoint["run_id"] == run_id
        and checkpoint["step"] == expected_run["steps"]
        and checkpoint["parameter_hash"] == terminal["terminal_parameter_hash"]
    )
    checks["checkpoint_tensors_finite"] = all(
        torch.isfinite(value).all().item()
        for value in checkpoint["model_state_dict"].values()
        if value.is_floating_point()
    )
    checks["terminal_summaries_finite"] = all(
        math.isfinite(terminal[name]) for name in ("first_loss", "mean_loss", "terminal_loss")
    )
    checks["terminal_summaries_exact"] = (
        terminal["first_loss"] == metrics[0]["loss"]
        and terminal["terminal_loss"] == metrics[-1]["loss"]
        and math.isclose(terminal["mean_loss"], sum(row["loss"] for row in metrics) / len(metrics), rel_tol=0.0, abs_tol=1e-12)
    )
    checks["result_identity"] = terminal["result_id"] == canonical({k: v for k, v in terminal.items() if k != "result_id"})

    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "training_run_integrity",
        "run_id": run_id,
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "result_id": terminal["result_id"],
        "metric_rows": len(metrics),
        "checkpoint_count": len(terminal["checkpoints"]),
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Training-run integrity only; learned capability, calibration, protected evaluation, hardware, and deployment remain unproven.",
    }
    evidence["evidence_id"] = canonical(evidence)
    (run_dir / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    summary = {key: evidence[key] for key in ("run_id", "passed", "checks_passed", "checks_total", "metric_rows", "checkpoint_count", "evidence_id")}
    print(json.dumps(summary, indent=2))
    if not passed:
        failed = [name for name, value in checks.items() if not value]
        print(json.dumps({"failed_checks": failed}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    main(parser.parse_args().run_id)
