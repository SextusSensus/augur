from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
RANK_POLICY_PATH = ROOT / "specs" / "round676_ranking_objective.json"
RANK_PREFLIGHT_PATH = ROOT / "build-round676-training" / "ranking-objective-preflight.json"
PREFLIGHT_PATH = ROOT / "build-round676-training" / "campaign-preflight.json"
RUNNER_PATH = ROOT / "train_round676_action_causal_campaign.py"
AUTH_DIR = ROOT / "build-round676-training" / "authorizations"
RUNS_DIR = ROOT / "build-round676-training" / "runs"
OUT_PATH = ROOT / "build-round676-training" / "campaign-preflight-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists() or AUTH_DIR.exists() or RUNS_DIR.exists():
        raise FileExistsError("campaign preflight verification requires preauthorization state")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    rank_policy = json.loads(RANK_POLICY_PATH.read_text(encoding="utf-8"))
    rank_preflight = json.loads(RANK_PREFLIGHT_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    payload = {key: value for key, value in preflight.items() if key != "evidence_id"}
    runner_source = RUNNER_PATH.read_text(encoding="utf-8")
    run_ids = [run["id"] for run in campaign["runs"]]
    seeds = [run["seed"] for run in campaign["runs"]]
    checks = {
        "preflight_identity_exact": preflight["evidence_id"] == canonical(payload),
        "preflight_all_checks_pass": preflight["passed"] is True and preflight["checks_passed"] == preflight["checks_total"] == 25 and all(preflight["checks"].values()),
        "ranking_preflight_exact": rank_preflight["passed"] is True and rank_preflight["evidence_id"] == campaign["ranking_objective_preflight_evidence_id"],
        "runner_hash_exact": sha(RUNNER_PATH) == campaign["runner_sha256"],
        "ranking_hash_exact": sha(ROOT / campaign["ranking_implementation"]) == campaign["ranking_implementation_sha256"] == rank_policy["implementation_sha256"],
        "run_ids_and_seeds_unique": len(run_ids) == len(set(run_ids)) == len(seeds) == len(set(seeds)) == 11,
        "run_kinds_exact": [sum(run["kind"] == kind for run in campaign["runs"]) for kind in ["primary", "ablation", "specialist"]] == [3, 5, 3],
        "ranked_control_split_exact": sum(run["ranking_enabled"] for run in campaign["runs"]) == 8 and sum(not run["ranking_enabled"] for run in campaign["runs"]) == 3,
        "step_budget_exact": sum(run["steps"] for run in campaign["runs"]) == campaign["total_optimizer_steps"] == 42000,
        "checkpoint_budget_exact": campaign["expected_checkpoint_count"] == 42 and campaign["checkpoint_every_steps"] == 1000,
        "terminal_selection_and_zero_retry": campaign["terminal_checkpoint_required"] is True and campaign["checkpoint_selection"].startswith("terminal checkpoint fixed") and campaign["retry_policy"].startswith("zero retry"),
        "fresh_state_only": campaign["fresh_initialization_each_run"] is True and campaign["round675_weight_or_optimizer_import_forbidden"] is True,
        "source_artifacts_bound": all(key in campaign for key in ["tensorization_id", "normalization_id", "candidate_construction_id"]),
        "receipt_before_model_and_optimizer": runner_source.index("authorization-consumed.json") < runner_source.index("build_model(") < runner_source.index("torch.optim.AdamW"),
        "ranking_modes_explicit": all(mode in runner_source for mode in ["ranked_one_step_only", "ranked_no_physics", "deterministic_within_task_action_permutation", "zero_normalized_action"]),
        "candidate_batch_train_only": "candidate_action_batch" in runner_source and "load_role_episode" not in runner_source and "h5py" not in runner_source,
        "finite_loss_and_gradient_guard": "torch.isfinite(loss)" in runner_source and "error_if_nonfinite=True" in runner_source,
        "terminal_checkpoint_used": '"terminal_checkpoint": checkpoints[-1]' in runner_source,
        "zero_preexecution_state": preflight["optimizer_created"] is False and preflight["optimizer_steps"] == preflight["calibration_open_count"] == preflight["protected_open_count"] == 0,
        "no_authorization_or_runs": not AUTH_DIR.exists() and not RUNS_DIR.exists(),
        "claim_boundary_noncapability": all(term in preflight["claim_boundary"].lower() for term in ["no optimizer", "capability", "deployment authority"]),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "training_campaign_preflight_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "campaign_sha256": sha(CAMPAIGN_PATH),
        "runner_sha256": sha(RUNNER_PATH),
        "campaign_preflight_evidence_id": preflight["evidence_id"],
        "authorized_runs": 0,
        "optimizer_steps": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Campaign mechanics and custody are verified; authorization, optimizer execution, trained capability, calibration, protected evaluation, hardware, and deployment remain absent.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "campaign_preflight_evidence_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
