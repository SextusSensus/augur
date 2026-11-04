from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import torch


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
AUTH_DIR = ROOT / "build-round675-training" / "authorizations"
RUNS_DIR = ROOT / "build-round675-training" / "runs"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main(run_id: str) -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    expected_run = next(x for x in campaign["runs"] if x["id"] == run_id)
    auth = json.loads((AUTH_DIR / f"{run_id}.json").read_text(encoding="utf-8"))
    run_dir = RUNS_DIR / run_id
    consumed = json.loads((run_dir / "authorization-consumed.json").read_text(encoding="utf-8"))
    terminal_path = run_dir / "terminal-result.json"
    terminal = json.loads(terminal_path.read_text(encoding="utf-8"))
    metrics_path = run_dir / "metrics.jsonl"
    metrics = [json.loads(line) for line in metrics_path.read_text(encoding="utf-8").splitlines()]
    checks = {
        "run_exact": terminal["run"] == expected_run == auth["run"] == consumed["run"],
        "authorization_consumed_once": auth["consumed"] is False and consumed["consumed"] is True and terminal["authorization_consumption_id"] == consumed["consumption_id"],
        "steps_exact": terminal["steps_completed"] == len(metrics) == expected_run["steps"],
        "metric_steps_contiguous": [x["step"] for x in metrics] == list(range(1, expected_run["steps"] + 1)),
        "all_metrics_finite": all(math.isfinite(x["loss"]) and math.isfinite(x["gradient_norm_preclip"]) and math.isfinite(x["learning_rate"]) and all(math.isfinite(v) for v in x["components"].values()) for x in metrics),
        "metrics_commitment": terminal["metrics_sha256"] == sha(metrics_path),
        "parameter_changed": terminal["initial_parameter_hash"] != terminal["terminal_parameter_hash"],
        "protected_closed": terminal["protected_open_count"] == 0,
        "old_state_excluded": terminal["round673_state_imported"] is False,
        "no_hardware_authority": terminal["hardware_or_deployment_authority"] is False,
    }
    expected_checkpoint_steps = list(range(1000, expected_run["steps"] + 1, 1000))
    if expected_checkpoint_steps[-1] != expected_run["steps"]:
        expected_checkpoint_steps.append(expected_run["steps"])
    checks["checkpoint_steps_exact"] = [x["step"] for x in terminal["checkpoints"]] == expected_checkpoint_steps
    checks["checkpoint_hashes_exact"] = all(sha(run_dir / row["path"]) == row["sha256"] for row in terminal["checkpoints"])
    final_checkpoint = torch.load(run_dir / terminal["terminal_checkpoint"]["path"], map_location="cpu", weights_only=False)
    checks["terminal_checkpoint_exact"] = final_checkpoint["round"] == 675 and final_checkpoint["run_id"] == run_id and final_checkpoint["step"] == expected_run["steps"] and final_checkpoint["parameter_hash"] == terminal["terminal_parameter_hash"]
    checks["checkpoint_tensors_finite"] = all(torch.isfinite(value).all() for value in final_checkpoint["model_state_dict"].values() if value.is_floating_point())
    identity_payload = {k: v for k, v in terminal.items() if k != "result_id"}
    checks["result_identity"] = terminal["result_id"] == canonical(identity_payload)
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "training_run_integrity",
        "run_id": run_id,
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "result_id": terminal["result_id"],
        "metric_rows": len(metrics),
        "checkpoint_count": len(terminal["checkpoints"]),
        "protected_open_count": 0,
        "claim_boundary": "Training-run integrity only; learned capability, calibration, protected evaluation, hardware, and deployment remain unproven."
    }
    evidence["evidence_id"] = canonical(evidence)
    out = run_dir / "verification.json"
    out.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["run_id", "passed", "checks_passed", "checks_total", "metric_rows", "checkpoint_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    main(parser.parse_args().run_id)
