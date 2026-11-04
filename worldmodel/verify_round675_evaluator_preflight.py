from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
FAILED_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight.json"
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight-attempt-2.json"
EVALUATOR_PATH = ROOT / "src" / "round675_evaluator.py"
PREFLIGHT_SOURCE_PATH = ROOT / "preflight_round675_evaluator.py"
OUT_PATH = ROOT / "build-round675-evaluation" / "evaluator-preflight-verification.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("evaluator preflight verification is one-shot")
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    failed = json.loads(FAILED_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    evaluator_source = EVALUATOR_PATH.read_text(encoding="utf-8")
    preflight_source = PREFLIGHT_SOURCE_PATH.read_text(encoding="utf-8")
    identity_payload = {key: value for key, value in preflight.items() if key != "evidence_id"}
    checks = {
        "protocol_evaluator_hash_exact": protocol["evaluator_implementation_sha256"] == sha(EVALUATOR_PATH) == preflight["evaluator_sha256"],
        "protocol_hash_exact": preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_identity_exact": preflight["custody_id"] == custody["custody_id"] == protocol["custody_id"],
        "preflight_evidence_identity_exact": preflight["evidence_id"] == canonical(identity_payload),
        "preflight_passed_all_checks": preflight["passed"] is True and preflight["checks_passed"] == preflight["checks_total"] == 21 and all(preflight["checks"].values()),
        "failed_attempt_preserved": failed["passed"] is False and failed["evidence_id"] == preflight["supersedes_failed_development_preflight_evidence_id"],
        "failure_was_verifier_only": list(key for key, value in failed["checks"].items() if not value) == ["terminal_parameter_identities_exact"],
        "all_models_and_tasks_exercised": preflight["model_count"] == 10 and set(preflight["development_probe_episode_ids"]) == set(protocol["specialists"]),
        "all_metric_paths_nonempty": all(value > 0 for group in [preflight["rollout_window_counts"], preflight["probabilistic_step_counts"], preflight["action_identification_trial_counts"]] for value in group.values()),
        "determinism_and_interventions_passed": all(preflight["checks"][key] for key in ["deterministic_replay_exact", "state_only_intervention_enforced", "primary_action_intervention_effective"]),
        "weights_and_checkpoint_boundary_passed": all(preflight["checks"][key] for key in ["terminal_parameter_identities_exact", "weights_unchanged", "noncustodied_model_rejected"]),
        "zero_optimizer_execution": preflight["optimizer_created"] is False and preflight["optimizer_steps"] == 0,
        "zero_hdf5_episode_groups": preflight["hdf5_episode_groups_opened"] == 0 and "load_role_episode" not in preflight_source,
        "zero_calibration_and_protected_open": preflight["calibration_open_count"] == preflight["protected_open_count"] == custody["calibration_open_count"] == custody["protected_open_count"] == 0,
        "zero_threshold_or_acceptance_fit": preflight["thresholds_fitted"] is False and preflight["acceptance_values_computed"] is False,
        "state_only_runtime_semantics_present": "zero_normalized_action" in evaluator_source and "torch.zeros_like(action_n)" in evaluator_source,
        "rollout_stride_machine_enforced": "stride_policy != \"equal_to_horizon\"" in evaluator_source,
        "open_authority_remains_false": protocol["calibration_open_authorized"] is False and protocol["protected_open_authorized"] is False,
        "claim_boundary_remains_noncapability": all(term in preflight["claim_boundary"] for term in ["no calibration", "capability verdict", "deployment authority"]),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "evaluator_preflight_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "preflight_evidence_id": preflight["evidence_id"],
        "preflight_source_sha256": sha(PREFLIGHT_SOURCE_PATH),
        "evaluator_sha256": sha(EVALUATOR_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Evaluator mechanics are verified on development tensors only; calibration, protected results, capability, hardware, safety, and deployment remain unproven and unauthorized.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "preflight_evidence_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
