from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
AUTHORIZATION = ROOT / "data/round-673-development-training-authorization.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    run_id = sys.argv[1] if len(sys.argv) == 2 else "primary-member-1"
    supported = {"primary-member-1", "primary-member-2", "primary-member-3", "state-only", "one-step-only", "no-body-adapter", "no-task-adapter", "no-relations", "specialist-aloha", "specialist-droid", "specialist-panda"}
    if run_id not in supported:
        raise ValueError("verifier accepts a preregistered 4,000-step multi-task run")
    run = ROOT / "data/round673-development-training" / run_id
    out = ROOT / f"data/round-673-{run_id}-training-evidence.json"
    authorization = json.loads(AUTHORIZATION.read_text())
    run_spec = authorization["runs"][run_id]
    result = json.loads((run / "result.json").read_text())
    lines = (run / "metrics.jsonl").read_bytes().splitlines(keepends=True)
    rows = [json.loads(line) for line in lines]
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    unsigned_result = dict(result)
    result_id = unsigned_result.pop("run_result_id")
    check("result_identity", result_id == hashlib.sha256(canonical(unsigned_result)).hexdigest(), result_id)
    check(
        "terminal_result",
        result.get("schema") == "worldmodel.round673.development-training-run-result.v1"
        and result.get("run_id") == run_id
        and result.get("optimizer_steps_completed") == result.get("maximum_steps") == run_spec["steps"]
        and result.get("terminal") is True
        and result.get("training_executed") is True,
        result.get("optimizer_steps_completed"),
    )
    check("authorization_custody", result.get("authorization_sha256") == sha256(AUTHORIZATION), result.get("authorization_sha256"))
    maximum_steps = int(run_spec["steps"])
    check("metric_count", len(rows) == maximum_steps, len(rows))
    check("metric_step_sequence", [row["step"] for row in rows] == list(range(1, maximum_steps + 1)), [rows[0]["step"], rows[-1]["step"]])
    check(
        "metrics_finite",
        all(math.isfinite(float(row[key])) for row in rows for key in ("loss", "gradient_norm", "learning_rate")),
        "loss/gradient/lr",
    )
    check("metrics_hash", sha256(run / "metrics.jsonl") == result.get("metrics_sha256"), result.get("metrics_sha256"))
    task_sets = {0: {"aloha-transfer-cube"}, 1: {"droid-instruction-conditioned"}, 2: {"panda-contact-push"}}
    expected_tasks = task_sets[run_spec["source_index"]] if "source_index" in run_spec else set().union(*task_sets.values())
    check("all_tasks_exercised", {row["task_id"] for row in rows} == expected_tasks, sorted({row["task_id"] for row in rows}))
    check("both_modes_exercised", {row["mode"] for row in rows} == {"teacher_forced", "closed_loop"}, sorted({row["mode"] for row in rows}))
    expected_horizons = {1} if run_spec["variant"] == "one_step_only" else {1, 2, 5, 10, 25}
    check("all_horizons_exercised", {row["horizon"] for row in rows} == expected_horizons, sorted({row["horizon"] for row in rows}))
    check("parameters_changed", len({row["parameter_digest"] for row in rows}) == maximum_steps, len({row["parameter_digest"] for row in rows}))

    checkpoint_steps = list(range(500, maximum_steps + 1, 500))
    checkpoint_ids: list[str] = []
    parent = "0" * 64
    packages_valid = True
    lineages_valid = True
    boundary_metrics_valid = True
    payloads_valid = True
    for step in checkpoint_steps:
        directory = run / "checkpoints" / f"{step:06d}"
        checkpoint = json.loads((directory / "checkpoint.json").read_text())
        manifest = json.loads((directory / "manifest.json").read_text())
        unsigned = dict(checkpoint)
        checkpoint_id = unsigned.pop("checkpoint_id")
        checkpoint_ids.append(checkpoint_id)
        files = {path.name: sha256(path) for path in directory.iterdir() if path.name != "manifest.json"}
        packages_valid &= manifest == {
            "schema": "worldmodel.round672.development-checkpoint-package.v1",
            "checkpoint_id": checkpoint_id,
            "files": files,
        }
        lineages_valid &= (
            checkpoint_id == hashlib.sha256(canonical(unsigned)).hexdigest()
            and checkpoint["optimizer_step"] == step
            and checkpoint["parent_checkpoint_id"] == parent
            and checkpoint["run_id"] == run_id
            and checkpoint["seed"] == run_spec["seed"]
            and checkpoint["variant"] == run_spec["variant"]
            and checkpoint["authorization_sha256"] == sha256(AUTHORIZATION)
            and checkpoint["functional_rollout_sha256"] == authorization["functional_rollout"]["sha256"]
            and checkpoint["round672_state_imported"] is False
            and checkpoint["planned_boundary"] is True
            and checkpoint["terminal"] is (step == maximum_steps)
        )
        boundary_metrics_valid &= checkpoint["metrics_sha256"] == hashlib.sha256(b"".join(lines[:step])).hexdigest()
        payloads_valid &= all(sha256(directory / name) == digest for name, digest in checkpoint["payloads"].items())
        parent = checkpoint_id
    check("checkpoint_inventory", sorted(path.name for path in (run / "checkpoints").iterdir()) == [f"{step:06d}" for step in checkpoint_steps], checkpoint_steps)
    check("checkpoint_packages", packages_valid, len(checkpoint_steps))
    check("checkpoint_lineage", lineages_valid and len(set(checkpoint_ids)) == len(checkpoint_ids), checkpoint_ids[-1])
    check("checkpoint_boundary_metrics", boundary_metrics_valid, len(checkpoint_steps))
    check("checkpoint_payloads", payloads_valid, len(checkpoint_steps) * 3)
    check("terminal_checkpoint_bound", result["last_checkpoint_id"] == checkpoint_ids[-1], checkpoint_ids[-1])
    consumption = json.loads((run / "authorization-consumed.json").read_text())
    registry = json.loads((ROOT / authorization["central_one_use_registry"] / f"{run_id}.json").read_text())
    unsigned_consumption = dict(consumption)
    consumption_id = unsigned_consumption.pop("consumption_id")
    check(
        "one_use_consumption",
        consumption == registry
        and consumption_id == hashlib.sha256(canonical(unsigned_consumption)).hexdigest()
        and consumption["run_id"] == run_id
        and consumption["step_before_consumption"] == 0
        and consumption["retry_count"] == 0,
        consumption_id,
    )
    check(
        "authority_remains_closed",
        all(result.get(key) is False for key in ("round672_state_imported", "external_seed_committed", "targets_opened", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")),
        "closed",
    )

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round673.primary-member-training-evidence.v1",
        "round": 673,
        "gate": 6,
        "run_id": run_id,
        "status": "pass" if passed == len(checks) else "fail",
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "optimizer_steps_completed": maximum_steps,
        "authorized_optimizer_steps": maximum_steps,
        "terminal_checkpoint_id": checkpoint_ids[-1],
        "run_result_id": result_id,
        "learned_capability_established": False,
        "evaluation_required": True,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    out.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
