from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

import torch

from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter
from src.round678_training_completion import (
    Round678TrainingCompletionError,
    canonical_id,
    sha256,
    verify_completed_campaign,
)


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs/round678_baseline_training_campaign.json"
SEAL_PATH = ROOT / "specs/round678_executable_training_runner_seal.json"
PREFLIGHT_PATH = ROOT / "build-round678-comparison/baseline-training-runner-preflight.json"
RUNNER_PATH = ROOT / "train_round678_baseline_run.py"
MODULE_PATH = ROOT / "src/round678_training_completion.py"
OUT = ROOT / "build-round678-comparison/training-completion-verifier-preflight.json"


def rejected(callable_) -> bool:
    try:
        callable_()
    except (Round678TrainingCompletionError, RuntimeError, KeyError, FileNotFoundError):
        return True
    return False


def write_result(path: Path, value: dict) -> None:
    value = {key: item for key, item in value.items() if key != "result_id"}
    value["result_id"] = canonical_id(value)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    seal = json.loads(SEAL_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    run_rows = [campaign["tdmpc2"], *campaign["task_policies"]["runs"]]
    with tempfile.TemporaryDirectory(prefix="round678-training-completion-") as tmp:
        package_root = Path(tmp)
        auth_dir = package_root / "build-round678-training/authorizations"
        auth_dir.mkdir(parents=True)
        for run in run_rows:
            run_id = run["run_id"]
            run_dir = package_root / "build-round678-training/runs" / run_id
            run_dir.mkdir(parents=True)
            auth = {
                "schema": "worldmodel.round678.baseline-run-authorization.v1",
                "authorized": True,
                "one_use": True,
                "run_id": run_id,
                "maximum_optimizer_steps": run["optimizer_steps"],
                "campaign_sha256": seal["campaign_sha256"],
                "runner_sha256": seal["runner_sha256"],
                "preflight_evidence_id": preflight["evidence_id"],
                "training_tensor_sha256": campaign["training_tensor_sha256"],
            }
            auth_path = auth_dir / f"{run_id}.json"
            auth_path.write_text(json.dumps(auth, indent=2) + "\n", encoding="utf-8")
            if run_id == campaign["tdmpc2"]["run_id"]:
                adapter = TDMPC2ArchitectureAdapter(ROOT, seed=run["seed"])
                state = {"model_state_dict": adapter.model.state_dict(), "seed": run["seed"], "campaign_sha256": seal["campaign_sha256"], "training_tensor_sha256": campaign["training_tensor_sha256"], "optimizer_steps": run["optimizer_steps"]}
                parameters = run["parameter_count"]
                examples = run["optimizer_steps"] * run["batch_size"] * run["sequence_horizon"]
                terminal_metrics = {"step": run["optimizer_steps"], "model_loss": 1.0, "policy_loss": 1.0, "model_grad_norm": 1.0, "policy_grad_norm": 1.0}
            else:
                adapter = TaskPolicyArchitectureAdapter(seed=run["seed"])
                model = adapter.policies[run["task"]]
                state = {"task": run["task"], "model_state_dict": model.state_dict(), "seed": run["seed"], "campaign_sha256": seal["campaign_sha256"], "training_tensor_sha256": campaign["training_tensor_sha256"], "optimizer_steps": run["optimizer_steps"]}
                parameters = sum(parameter.numel() for parameter in model.parameters())
                examples = run["optimizer_steps"] * campaign["task_policies"]["batch_size"]
                terminal_metrics = {"step": run["optimizer_steps"], "loss": 1.0, "grad_norm": 1.0}
            checkpoint = run_dir / "terminal-checkpoint.pt"
            torch.save(state, checkpoint)
            metrics_path = run_dir / "training-metrics.json"
            if run_id == campaign["tdmpc2"]["run_id"]:
                metrics = [{"step": step, "model_loss": 1.0, "policy_loss": 1.0, "model_grad_norm": 1.0, "policy_grad_norm": 1.0} for step in range(1, run["optimizer_steps"] + 1)]
            else:
                metrics = [{"step": step, "loss": 1.0, "grad_norm": 1.0} for step in range(1, run["optimizer_steps"] + 1)]
            metrics_path.write_text(json.dumps(metrics, separators=(",", ":")) + "\n", encoding="utf-8")
            result = {
                "schema": "worldmodel.round678.baseline-training-result.v1", "run_id": run_id,
                "status": "completed_terminal_checkpoint", "optimizer_steps": run["optimizer_steps"],
                "training_metrics_path": f"build-round678-training/runs/{run_id}/training-metrics.json",
                "training_metrics_sha256": sha256(metrics_path), "training_metrics_row_count": len(metrics),
                "terminal_metrics": metrics[-1], "all_metrics_finite": True,
                "checkpoint_path": f"build-round678-training/runs/{run_id}/terminal-checkpoint.pt",
                "checkpoint_sha256": sha256(checkpoint), "terminal_checkpoint_bytes": checkpoint.stat().st_size,
                "resources": {"trainable_parameter_count": parameters, "optimizer_steps": run["optimizer_steps"], "transition_examples_consumed": examples, "accelerator_model": "synthetic-preflight-cpu", "accelerator_time_seconds": 0.0, "wall_time_seconds": 1.0, "peak_accelerator_memory_bytes": 0},
                "authorization_sha256": sha256(auth_path), "retry_count": 0,
                "calibration_or_protected_access": False, "hardware_dispatch_performed": False,
                "deployment_approved": False, "physical_execution_authorized": False,
            }
            write_result(run_dir / "terminal-result.json", result)

        def verify():
            return verify_completed_campaign(package_root, CAMPAIGN_PATH, SEAL_PATH, PREFLIGHT_PATH, RUNNER_PATH, architecture_root=ROOT)

        completion_a = verify()
        completion_b = verify()
        checks = {
            "four_runs_verified": completion_a["run_count"] == 4 and len(completion_a["runs"]) == 4,
            "all_strictly_loaded": completion_a["all_terminal_checkpoints_strictly_loaded"] is True,
            "all_authorizations_verified": completion_a["all_authorizations_verified"] is True,
            "all_resources_accounted": completion_a["all_resources_accounted"] is True,
            "completion_repeat_stable": completion_a == completion_b,
            "completion_identity_exact": completion_a["completion_id"] == canonical_id({key: value for key, value in completion_a.items() if key != "completion_id"}),
            "zero_retry_and_no_forbidden_access": completion_a["retry_count"] == 0 and completion_a["calibration_or_protected_access"] is False and completion_a["hardware_dispatch_count"] == 0,
            "unique_parameter_hashes": len({row["parameter_hash"] for row in completion_a["runs"]}) == 4,
        }
        first_run = run_rows[0]["run_id"]
        first_result_path = package_root / "build-round678-training/runs" / first_run / "terminal-result.json"
        original_result = first_result_path.read_text(encoding="utf-8")
        altered = json.loads(original_result)
        altered["optimizer_steps"] -= 1
        write_result(first_result_path, altered)
        checks["wrong_step_count_rejected"] = rejected(verify)
        first_result_path.write_text(original_result, encoding="utf-8")
        first_auth_path = auth_dir / f"{first_run}.json"
        original_auth = first_auth_path.read_text(encoding="utf-8")
        false_auth = json.loads(original_auth)
        false_auth["authorized"] = False
        first_auth_path.write_text(json.dumps(false_auth, indent=2) + "\n", encoding="utf-8")
        altered = json.loads(original_result)
        altered["authorization_sha256"] = sha256(first_auth_path)
        write_result(first_result_path, altered)
        checks["false_authorization_rejected"] = rejected(verify)
        first_auth_path.write_text(original_auth, encoding="utf-8")
        first_result_path.write_text(original_result, encoding="utf-8")
        altered = json.loads(original_result)
        altered["resources"]["transition_examples_consumed"] -= 1
        write_result(first_result_path, altered)
        checks["wrong_example_accounting_rejected"] = rejected(verify)
        first_result_path.write_text(original_result, encoding="utf-8")
        first_metrics_path = package_root / "build-round678-training/runs" / first_run / "training-metrics.json"
        original_metrics = first_metrics_path.read_text(encoding="utf-8")
        altered_metrics = json.loads(original_metrics)
        altered_metrics[1]["step"] = 1
        first_metrics_path.write_text(json.dumps(altered_metrics, separators=(",", ":")) + "\n", encoding="utf-8")
        altered = json.loads(original_result)
        altered["training_metrics_sha256"] = sha256(first_metrics_path)
        write_result(first_result_path, altered)
        checks["discontinuous_metric_trace_rejected"] = rejected(verify)
        first_metrics_path.write_text(original_metrics, encoding="utf-8")
        first_result_path.write_text(original_result, encoding="utf-8")
        altered = json.loads(original_result)
        altered["calibration_or_protected_access"] = True
        write_result(first_result_path, altered)
        checks["protected_access_claim_rejected"] = rejected(verify)
        first_result_path.write_text(original_result, encoding="utf-8")
        first_checkpoint = package_root / "build-round678-training/runs" / first_run / "terminal-checkpoint.pt"
        original_checkpoint = first_checkpoint.read_bytes()
        checkpoint_state = torch.load(first_checkpoint, map_location="cpu", weights_only=False)
        first_tensor_key = next(key for key, value in checkpoint_state["model_state_dict"].items() if isinstance(value, torch.Tensor))
        del checkpoint_state["model_state_dict"][first_tensor_key]
        torch.save(checkpoint_state, first_checkpoint)
        altered = json.loads(original_result)
        altered["checkpoint_sha256"] = sha256(first_checkpoint)
        altered["terminal_checkpoint_bytes"] = first_checkpoint.stat().st_size
        write_result(first_result_path, altered)
        checks["architecture_mismatch_rejected"] = rejected(verify)
        first_checkpoint.write_bytes(original_checkpoint)
        first_result_path.write_text(original_result, encoding="utf-8")
        missing_result = first_result_path.with_suffix(".missing")
        first_result_path.rename(missing_result)
        checks["incomplete_run_rejected"] = rejected(verify)
        missing_result.rename(first_result_path)
    evidence = {
        "schema": "worldmodel.round678.training-completion-verifier-preflight.v1", "round": 678,
        "passed": all(checks.values()), "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "verifier_module_sha256": sha256(MODULE_PATH), "campaign_sha256": sha256(CAMPAIGN_PATH),
        "synthetic_checkpoint_count": 4, "optimizer_created": False, "training_executed": False,
        "real_training_output_count": 0, "protected_access_performed": False, "hardware_dispatch_count": 0,
        "percentage_awarded": 0.0,
        "claim_boundary": "Synthetic initialized-checkpoint verification only; no optimizer, training, protected comparison, capability, hardware, safety, or deployment evidence.",
    }
    evidence["evidence_id"] = canonical_id(evidence)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "verifier_module_sha256", "evidence_id")}, indent=2))
    if not evidence["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
