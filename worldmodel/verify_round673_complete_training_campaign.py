from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
AUTHORIZATION = ROOT / "data/round-673-development-training-authorization.json"
CAMPAIGN = ROOT / "data/round673-development-training"
OUT = ROOT / "data/round-673-complete-training-campaign-evidence.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(probability * (len(ordered) - 1)))]


def main() -> int:
    authorization = json.loads(AUTHORIZATION.read_text())
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    runs = authorization["runs"]
    registry = CAMPAIGN / "authorization-consumption"
    expected_entries = {f"{run_id}.json" for run_id in runs}
    check("registry_inventory", {path.name for path in registry.iterdir()} == expected_entries, len(expected_entries))
    check("run_directory_inventory", {path.name for path in CAMPAIGN.iterdir()} == set(runs) | {"authorization-consumption"}, len(runs))

    total_steps = 0
    total_checkpoints = 0
    all_finite = True
    all_terminal = True
    all_evidence_pass = True
    consumption_unique = True
    result_ids: list[str] = []
    checkpoint_ids: list[str] = []
    parameter_digests: list[str] = []
    task_counts: Counter[str] = Counter()
    mode_counts: Counter[str] = Counter()
    horizon_counts: Counter[int] = Counter()
    run_summaries: dict[str, object] = {}
    consumption_ids: list[str] = []

    for run_id, run_spec in runs.items():
        directory = CAMPAIGN / run_id
        result = json.loads((directory / "result.json").read_text())
        evidence = json.loads((ROOT / f"data/round-673-{run_id}-training-evidence.json").read_text())
        rows = [json.loads(line) for line in (directory / "metrics.jsonl").read_text().splitlines()]
        consumption = json.loads((directory / "authorization-consumed.json").read_text())
        registry_consumption = json.loads((registry / f"{run_id}.json").read_text())
        checkpoint_directories = sorted((directory / "checkpoints").iterdir())
        checkpoints = [json.loads((path / "checkpoint.json").read_text()) for path in checkpoint_directories]

        total_steps += len(rows)
        total_checkpoints += len(checkpoints)
        result_ids.append(result["run_result_id"])
        checkpoint_ids.extend(checkpoint["checkpoint_id"] for checkpoint in checkpoints)
        parameter_digests.extend(row["parameter_digest"] for row in rows)
        task_counts.update(row["task_id"] for row in rows)
        mode_counts.update(row["mode"] for row in rows)
        horizon_counts.update(int(row["horizon"]) for row in rows)
        consumption_ids.append(consumption["consumption_id"])
        all_finite &= all(math.isfinite(float(row[key])) for row in rows for key in ("loss", "gradient_norm", "learning_rate"))
        all_terminal &= (
            result["terminal"] is True
            and result["optimizer_steps_completed"] == result["maximum_steps"] == run_spec["steps"]
            and result["last_checkpoint_id"] == checkpoints[-1]["checkpoint_id"]
            and sha256(directory / "metrics.jsonl") == result["metrics_sha256"]
        )
        all_evidence_pass &= evidence["status"] == "pass" and evidence["checks_passed"] == evidence["checks_total"] == 19
        consumption_unique &= consumption == registry_consumption and consumption["run_id"] == run_id and consumption["retry_count"] == 0
        losses = [float(row["loss"]) for row in rows]
        gradients = [float(row["gradient_norm"]) for row in rows]
        run_summaries[run_id] = {
            "steps": len(rows),
            "checkpoints": len(checkpoints),
            "terminal_checkpoint_id": checkpoints[-1]["checkpoint_id"],
            "result_id": result["run_result_id"],
            "loss_median": percentile(losses, 0.5),
            "loss_p95": percentile(losses, 0.95),
            "loss_max": max(losses),
            "gradient_norm_median": percentile(gradients, 0.5),
            "gradient_norm_p95": percentile(gradients, 0.95),
            "gradient_norm_max": max(gradients),
            "task_ids": sorted({row["task_id"] for row in rows}),
            "modes": sorted({row["mode"] for row in rows}),
            "horizons": sorted({int(row["horizon"]) for row in rows}),
            "evidence_identity": evidence["evidence_identity"],
        }

    check("all_individual_evidence_pass", all_evidence_pass, len(runs))
    check("all_terminal_results", all_terminal, len(runs))
    check("total_optimizer_steps", total_steps == authorization["maximum_total_steps"] == 38000, total_steps)
    check("checkpoint_total", total_checkpoints == 76, total_checkpoints)
    check("all_metrics_finite", all_finite, total_steps)
    check("one_use_receipts", consumption_unique and len(set(consumption_ids)) == len(runs), len(set(consumption_ids)))
    check("unique_run_results", len(set(result_ids)) == len(runs), len(set(result_ids)))
    check("unique_checkpoint_ids", len(set(checkpoint_ids)) == total_checkpoints, len(set(checkpoint_ids)))
    check("unique_parameter_trajectory", len(set(parameter_digests)) == total_steps, len(set(parameter_digests)))
    check("primary_budget", sum(summary["steps"] for name, summary in run_summaries.items() if name.startswith("primary-member")) == 12000, 12000)
    check("ablation_budget", sum(summary["steps"] for name, summary in run_summaries.items() if name in {"state-only", "one-step-only", "no-body-adapter", "no-task-adapter", "no-relations"}) == 20000, 20000)
    check("specialist_budget", sum(summary["steps"] for name, summary in run_summaries.items() if name.startswith("specialist-")) == 6000, 6000)
    check("authority_closed", all(json.loads((CAMPAIGN / name / "result.json").read_text())[key] is False for name in runs for key in ("round672_state_imported", "external_seed_committed", "targets_opened", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")), "closed")

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round673.complete-training-campaign-evidence.v1",
        "round": 673,
        "gate": 6,
        "status": "pass" if passed == len(checks) else "fail",
        "authorization_sha256": sha256(AUTHORIZATION),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "runs_completed": len(runs),
        "runs_authorized": len(runs),
        "optimizer_steps_completed": total_steps,
        "optimizer_steps_authorized": authorization["maximum_total_steps"],
        "checkpoint_count": total_checkpoints,
        "task_step_counts": dict(sorted(task_counts.items())),
        "mode_step_counts": dict(sorted(mode_counts.items())),
        "horizon_step_counts": {str(key): horizon_counts[key] for key in sorted(horizon_counts)},
        "run_summaries": run_summaries,
        "training_complete": passed == len(checks),
        "learned_capability_established": False,
        "heldout_evaluation_required": True,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    OUT.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
