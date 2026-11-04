from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNBOOK = ROOT / "specs/round678_end_to_end_operator_runbook.json"
PROGRESS = ROOT / "data/round678-progress.json"
OUT = ROOT / "build-round678-comparison/end-to-end-readiness-audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def evidence(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> None:
    runbook = json.loads(RUNBOOK.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS.read_text(encoding="utf-8"))
    stage = {row["id"]: row for row in runbook["stages"]}
    training = evidence("build-round678-comparison/executable-training-runner-audit.json")
    completion = evidence("build-round678-comparison/training-completion-verifier-preflight.json")
    bundle = evidence("build-round678-comparison/trained-provider-bundle-preflight.json")
    custody = evidence("build-round678-comparison/protected-comparison-custody-preflight.json")
    choices = evidence("build-round678-comparison/four-system-choice-runner-preflight.json")
    evaluator = evidence("build-round678-comparison/protected-comparison-evaluator-preflight.json")
    protected_once = evidence("build-round678-comparison/protected-comparison-once-preflight.json")
    collector = evidence("build-round678-comparison/fresh-simulator-collector-preflight.json")
    collection_authorization = evidence("build-round678-comparison/collection-authorization-workflow-preflight.json")
    training_authorization = evidence("build-round678-comparison/training-authorization-workflow-preflight.json")
    choice_authorization = evidence("build-round678-comparison/choice-authorization-workflow-preflight.json")
    protected_open_authorization = evidence("build-round678-comparison/protected-open-authorization-workflow-preflight.json")
    external_hil_handoff = evidence("build-round678-comparison/external-hil-handoff-preflight.json")
    operator_state = evidence("build-round678-comparison/research-to-product-state-machine-preflight.json")
    training_environment = evidence("build-round678-comparison/training-environment-preflight.json")
    training_staging = evidence("build-round678-comparison/training-authorization-staging-preflight.json")
    training_handoff = evidence("build-round678-comparison/training-operator-handoff-audit.json")
    templates = [
        evidence("examples/round678-baseline-training-authorization.template.json"),
        evidence("examples/round678-four-system-choice-authorization.template.json"),
        evidence("examples/round678-protected-comparison-authorization.template.json"),
        evidence("examples/round678-fresh-simulator-collection-authorization.template.json"),
    ]
    current = runbook["current_truth"]
    checks = {
        "runbook_schema_round_status": runbook["schema"] == "worldmodel.round678.end-to-end-operator-runbook.v1" and runbook["round"] == 678 and runbook["status"].startswith("frozen_truthful_runbook_"),
        "seven_ordered_stages": [row["order"] for row in runbook["stages"]] == list(range(1, 8)) and len(stage) == 7,
        "operator_state_machine_current_and_green": operator_state["passed"] and operator_state["checks_passed"] == operator_state["checks_total"] == 10 and operator_state["evidence_id"] == progress["research_to_product_state_machine_evidence_id"],
        "operator_state_command_present": runbook["operator_state_command"] == "python inspect_round678_research_to_product_state.py" and runbook["operator_state_contract"] == "specs/round678_research_to_product_state_machine.json",
        "training_runner_current_and_green": training["passed"] and training["checks_passed"] == training["checks_total"] == 13 and training["evidence_id"] == progress["executable_training_runner_audit_evidence_id"],
        "training_environment_current_and_green": training_environment["passed"] and training_environment["checks_passed"] == training_environment["checks_total"] == 12 and training_environment["evidence_id"] == progress["training_environment_preflight_evidence_id"],
        "training_environment_command_present": stage["authorize_and_train_four_baselines"]["environment_preflight_command"] == "python audit_round678_training_environment.py" and "8 GB VRAM" in stage["authorize_and_train_four_baselines"]["environment_requirement"],
        "training_authorization_staging_current_and_green": training_staging["passed"] and training_staging["checks_passed"] == training_staging["checks_total"] == 9 and training_staging["evidence_id"] == progress["training_authorization_staging_evidence_id"],
        "training_operator_handoff_current_and_green": training_handoff["passed"] and training_handoff["checks_passed"] == training_handoff["checks_total"] == 12 and training_handoff["evidence_id"] == progress["training_operator_handoff_evidence_id"],
        "completion_verifier_current_and_green": completion["passed"] and completion["checks_passed"] == completion["checks_total"] == 15 and completion["evidence_id"] == progress["training_completion_verifier_preflight_evidence_id"],
        "provider_bundle_current_and_green": bundle["passed"] and bundle["checks_passed"] == bundle["checks_total"] == 18 and bundle["evidence_id"] == progress["trained_provider_bundle_preflight_evidence_id"],
        "input_custody_current_and_green": custody["passed"] and custody["checks_passed"] == custody["checks_total"] == 15 and custody["evidence_id"] == progress["protected_comparison_custody_preflight_evidence_id"],
        "choice_runner_current_and_green": choices["passed"] and choices["checks_passed"] == choices["checks_total"] == 23 and choices["evidence_id"] == progress["four_system_choice_runner_preflight_evidence_id"],
        "evaluator_current_and_green": evaluator["passed"] and evaluator["checks_passed"] == evaluator["checks_total"] == 17 and evaluator["evidence_id"] == progress["protected_comparison_evaluator_preflight_evidence_id"],
        "one_open_runner_current_and_green": protected_once["passed"] and protected_once["checks_passed"] == protected_once["checks_total"] == 20 and protected_once["evidence_id"] == progress["protected_comparison_once_preflight_evidence_id"],
        "runner_hashes_current": sha(ROOT / "train_round678_baseline_run.py") == progress["executable_training_runner_sha256"] and sha(ROOT / "run_round678_four_system_choice_freeze.py") == progress["four_system_choice_runner_sha256"] and sha(ROOT / "run_round678_protected_comparison_once.py") == progress["protected_comparison_once_runner_sha256"],
        "all_public_authorizations_false": all(template["authorized"] is False for template in templates),
        "all_execution_retries_false": all(row.get("retry_allowed") is False for row in runbook["stages"] if "retry_allowed" in row),
        "four_training_commands_exact": len(stage["authorize_and_train_four_baselines"]["commands"]) == 4 and stage["authorize_and_train_four_baselines"]["expected_output_count"] == 4 and all("build-round678-training/authorizations/" in command for command in stage["authorize_and_train_four_baselines"]["commands"]),
        "canonical_authorization_staging_command_present": stage["authorize_and_train_four_baselines"]["authorization_staging_command"].startswith("python stage_round678_training_authorizations.py") and stage["authorize_and_train_four_baselines"]["operator_handoff"] == "build-round678-operator-handoff/README.md",
        "training_authorization_workflow_current_and_green": training_authorization["passed"] and training_authorization["checks_passed"] == training_authorization["checks_total"] == 17 and training_authorization["evidence_id"] == progress["training_authorization_workflow_evidence_id"],
        "training_authorization_operator_commands_present": stage["authorize_and_train_four_baselines"]["authorization_draft_command"].startswith("python prepare_round678_training_authorization_package.py") and stage["authorize_and_train_four_baselines"]["authorization_command"].endswith("--authorize") and stage["authorize_and_train_four_baselines"]["authorization_verification_command"].endswith("--require-authorized"),
        "fresh_collector_current_and_green": collector["audit_passed"] and collector["checks_passed"] == collector["checks_total"] == 14 and collector["evidence_id"] == progress["fresh_simulator_collector_preflight_evidence_id"],
        "fresh_collector_implemented_and_commanded": stage["reserve_and_collect_fresh_simulator_campaign"]["implementation_status"] == "implemented_and_preflighted" and stage["reserve_and_collect_fresh_simulator_campaign"]["collector_command"].startswith("python collect_round678_fresh_simulator_campaign.py"),
        "collection_authorization_workflow_current_and_green": collection_authorization["passed"] and collection_authorization["checks_passed"] == collection_authorization["checks_total"] == 16 and collection_authorization["evidence_id"] == progress["fresh_collection_authorization_workflow_evidence_id"],
        "collection_authorization_operator_commands_present": stage["reserve_and_collect_fresh_simulator_campaign"]["authorization_draft_command"].startswith("python prepare_round678_fresh_collection_authorization.py") and stage["reserve_and_collect_fresh_simulator_campaign"]["authorization_command"].endswith("--authorize") and stage["reserve_and_collect_fresh_simulator_campaign"]["authorization_verification_command"].endswith("--require-authorized"),
        "fresh_campaign_minimum_exact": stage["reserve_and_collect_fresh_simulator_campaign"]["minimum_episode_count"] == 90 and stage["reserve_and_collect_fresh_simulator_campaign"]["minimum_episode_count_per_task"] == 30,
        "choice_count_exact": stage["authorize_and_freeze_four_system_choices"]["expected_choice_count"] == 360,
        "choice_authorization_workflow_current_and_green": choice_authorization["passed"] and choice_authorization["checks_passed"] == choice_authorization["checks_total"] == 16 and choice_authorization["evidence_id"] == progress["choice_authorization_workflow_evidence_id"],
        "choice_authorization_operator_commands_present": stage["authorize_and_freeze_four_system_choices"]["authorization_draft_command"].startswith("python prepare_round678_choice_authorization.py") and stage["authorize_and_freeze_four_system_choices"]["authorization_command"].endswith("--authorize") and stage["authorize_and_freeze_four_system_choices"]["authorization_verification_command"].endswith("--require-authorized"),
        "one_open_and_zero_extra_read": stage["authorize_open_evaluate_and_verify_once"]["maximum_outcome_open_count"] == 1 and stage["authorize_open_evaluate_and_verify_once"]["additional_verifier_outcome_read_count"] == 0,
        "protected_open_authorization_workflow_current_and_green": protected_open_authorization["passed"] and protected_open_authorization["checks_passed"] == protected_open_authorization["checks_total"] == 18 and protected_open_authorization["evidence_id"] == progress["protected_open_authorization_workflow_evidence_id"],
        "protected_open_operator_commands_present": stage["authorize_open_evaluate_and_verify_once"]["custodian_commitment_command"].startswith("python prepare_round678_protected_outcome_custody.py") and stage["authorize_open_evaluate_and_verify_once"]["authorization_draft_command"].startswith("python prepare_round678_protected_open_authorization.py") and stage["authorize_open_evaluate_and_verify_once"]["authorization_command"].endswith("--authorize") and stage["authorize_open_evaluate_and_verify_once"]["authorization_verification_command"].endswith("--require-authorized"),
        "external_hil_handoff_current_and_green": external_hil_handoff["passed"] and external_hil_handoff["checks_passed"] == external_hil_handoff["checks_total"] == 16 and external_hil_handoff["evidence_id"] == progress["external_hil_handoff_preflight_evidence_id"],
        "external_hil_handoff_implemented_but_evidence_pending": stage["external_robot_or_exact_controller_hil"]["implementation_status"] == "round678_handoff_implemented_and_preflighted_external_execution_pending" and stage["external_robot_or_exact_controller_hil"]["handoff_command"].startswith("python prepare_round678_external_hil_handoff.py") and external_hil_handoff["external_evidence_accepted"] is False,
        "zero_real_training_outputs": current["training_output_count"] == progress["training_run_output_count"] == 0 and not (ROOT / "build-round678-training/runs").exists(),
        "zero_real_source_choices_outcomes": current["fresh_real_episode_count"] == progress["real_round678_source_episode_count"] == 0 and current["real_provider_execution_count"] == progress["real_provider_execution_count"] == 0 and current["real_choice_freeze_count"] == progress["real_round678_choice_freeze_count"] == 0 and current["protected_outcome_open_count"] == progress["protected_outcome_open_count"] == 0,
        "zero_hardware_and_authority": current["hardware_dispatch_count"] == progress["hardware_dispatch_count"] == 0 and progress["deployment_approved"] is False and progress["physical_execution_authority"] is False,
        "readiness_truthfully_false": current["simulator_execution_ready"] is False and current["overall_product_complete"] is False,
        "progress_not_inflated": current["progress_percent"] == progress["current_progress_percent"] == 97.34 and progress["percentage_awarded"] == 0.0,
    }
    blockers = {
        "training_authorization_and_four_real_runs": current["training_output_count"] == 0,
        "fresh_real_campaign_and_independent_custody": current["fresh_real_episode_count"] == 0,
        "choice_and_open_authorizations": current["real_choice_freeze_count"] == 0 and current["protected_outcome_open_count"] == 0,
        "external_robot_or_exact_controller_hil": current["hardware_dispatch_count"] == 0,
    }
    result = {
        "schema": "worldmodel.round678.end-to-end-readiness-audit.v1",
        "round": 678,
        "audit_passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "runbook_sha256": sha(RUNBOOK),
        "simulator_execution_ready": False,
        "overall_research_to_product_complete": False,
        "open_blockers": blockers,
        "open_blocker_count": sum(blockers.values()),
        "training_executed": False,
        "protected_outcome_open_count": 0,
        "hardware_dispatch_count": 0,
        "percentage_awarded": 0.0,
        "claim_boundary": "The runbook and implemented gates are internally consistent; the fresh simulator collector is development-preflighted, while real training, the fresh protected campaign, protected execution, and external HIL remain incomplete.",
    }
    result["evidence_id"] = canonical(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("audit_passed", "checks_passed", "checks_total", "simulator_execution_ready", "overall_research_to_product_complete", "open_blocker_count", "evidence_id")}, indent=2))
    if not result["audit_passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
