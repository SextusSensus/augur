#!/usr/bin/env python3
"""Round 642 Gate 8 crash recovery, atomic commit, audit, and idempotence Gauntlet."""
from __future__ import annotations

import hashlib
import json
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_fault_recovery_audit import CRITICAL_ARTIFACTS, inspect_fault_recovery_transaction
from src.platform_owned_multistep_training_loop import InjectedTrainingJobFailure, build_multistep_training_transaction
from src.platform_owned_training_job_runner import compile_preflight, run_job
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-fault-recovery-audit-idempotence-evidence.json"
PACKAGE = ROOT / "packages/round-642-fault-recovery-audit-idempotence"


def configure(job: Path) -> None:
    path = job.parent / "authorization-request.json"; request = json.loads(path.read_text()); request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); path.write_bytes(canonical(request))


def build(compiled: dict, job: Path, output: Path, **kwargs):
    return build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True, postfreeze_evaluation=True, signed_export=True, fault_recovery_audit=True, **kwargs)


def identity(value: dict, field: str) -> str: return hashlib.sha256(canonical({key: item for key, item in value.items() if key != field})).hexdigest()


def repair_outer(package: Path) -> None:
    journal = json.loads((package / "journal.json").read_text()); (package / "artifact_manifest.json").write_bytes(canonical({"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}))


def rejected(package: Path, job: Path, compiled: dict) -> bool:
    try: inspect_fault_recovery_transaction(package, job, compiled); return False
    except (ContractValidationError, KeyError, ValueError, RuntimeError): return True


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]; checks = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base / "baseline"); configure(job); compiled = compile_preflight(job); output = job.parent / "training-output"; baseline = run_job(job); audit = baseline["audit"]
        check("eight_event_audit_chain_is_complete", audit["completed_stages"] == ["authorize", "intake", "sample_and_train", "validate_and_select", "calibrate", "blind_test", "export", "finalize"] and audit["terminal_event_hash"] == baseline["journal"]["events"][-1]["event_hash"])
        check("critical_artifact_receipts_are_complete", set(audit["artifact_sha256"]) == set(CRITICAL_ARTIFACTS) and all(audit["artifact_sha256"][name] == hashlib.sha256((output / relative).read_bytes()).hexdigest() for name, relative in CRITICAL_ARTIFACTS.items()))
        check("checkpoint_audit_chain_is_complete", audit["checkpoint_count"] == 2 and [row["checkpoint_id"] for row in audit["checkpoint_chain"]] == baseline["loop"]["checkpoint_ids"])
        before_bytes = {path.relative_to(output).as_posix(): path.read_bytes() for path in output.rglob("*") if path.is_file()}; marker = output / "journal.json"; before_mtime = marker.stat().st_mtime_ns; replay = run_job(job); after_bytes = {path.relative_to(output).as_posix(): path.read_bytes() for path in output.rglob("*") if path.is_file()}
        check("idempotent_replay_preserves_exact_package", replay["audit"]["audit_id"] == audit["audit_id"] and before_bytes == after_bytes and marker.stat().st_mtime_ns == before_mtime)
        try: build(compiled, job, output, fault_before_commit=True); precommit_failed = False
        except InjectedTrainingJobFailure: precommit_failed = True
        check("precommit_failure_preserves_previous_output", precommit_failed and before_bytes == {path.relative_to(output).as_posix(): path.read_bytes() for path in output.rglob("*") if path.is_file()} and inspect_fault_recovery_transaction(output, job, compiled)["audit"]["audit_id"] == audit["audit_id"])
        fresh_job, _ = materialize(base / "fresh-precommit"); configure(fresh_job); fresh_compiled = compile_preflight(fresh_job); fresh_output = fresh_job.parent / "training-output"
        try: build(fresh_compiled, fresh_job, fresh_output, fault_before_commit=True); fresh_failed = False
        except InjectedTrainingJobFailure: fresh_failed = True
        check("failed_fresh_commit_publishes_no_partial_output", fresh_failed and not fresh_output.exists() and not list(fresh_output.parent.glob(fresh_output.name + ".previous-*")))
        crash_job, _ = materialize(base / "checkpoint-crash"); configure(crash_job); crash_compiled = compile_preflight(crash_job); crash_output = crash_job.parent / "training-output"; recovery = crash_job.parent / "training-output.recovery"
        try: build(crash_compiled, crash_job, crash_output, fault_after_checkpoint_sequence=1); checkpoint_failed = False
        except InjectedTrainingJobFailure: checkpoint_failed = True
        check("postcheckpoint_failure_publishes_no_partial_output", checkpoint_failed and not crash_output.exists())
        check("postcheckpoint_failure_leaves_exact_recovery_state", (recovery / "000001/checkpoint.json").is_file() and (recovery / "resume-000001.json").is_file() and not (recovery / "000002").exists())
        resumed = run_job(crash_job, recovery / "000001")
        check("checkpoint_resume_completes_terminal_journey", resumed["terminal_status"]["status"] == "completed_contract_probe_not_deployable" and resumed["audit"]["resumed_from_checkpoint_id"] == resumed["loop"]["checkpoint_ids"][0])
        metric_fields = ("test_state_rmse", "test_event_brier", "test_calibrated_coverage", "valid_horizon_count")
        check("resumed_model_and_metrics_match_uninterrupted", (crash_output / "validation/selected-model.safetensors").read_bytes() == (output / "validation/selected-model.safetensors").read_bytes() and all(resumed["evaluation"]["metrics"][key] == baseline["evaluation"]["metrics"][key] for key in metric_fields))
        check("resumed_audit_reinspection_passes", inspect_fault_recovery_transaction(crash_output, crash_job, crash_compiled)["audit"] == resumed["audit"])
        check("recovery_does_not_escalate_evidence", resumed["audit"]["authentic_external_training_accepted"] is resumed["audit"]["authentic_external_evaluation_accepted"] is resumed["terminal_status"]["deployment_approved"] is False)
        attacks = []
        for name, mutate, resign in (
            ("artifact", lambda value: value["artifact_sha256"].update({"export_model": "0" * 64}), True),
            ("checkpoint", lambda value: value["checkpoint_chain"][0].update({"checkpoint_id": "0" * 64}), True),
            ("claim", lambda value: value.update({"authentic_external_training_accepted": True}), True),
        ):
            target = base / ("attack-audit-" + name); shutil.copytree(output, target); path = target / "audit/fault-recovery-audit.json"; value = json.loads(path.read_text()); mutate(value)
            if resign: value["audit_id"] = identity(value, "audit_id")
            path.write_bytes(canonical(value)); repair_outer(target); attacks.append(rejected(target, job, compiled))
        check("fully_resigned_artifact_and_checkpoint_receipt_attacks_rejected", attacks[0] and attacks[1])
        check("fully_resigned_audit_claim_attack_rejected", attacks[2])
        journal_attack = base / "attack-journal"; shutil.copytree(output, journal_attack); journal = json.loads((journal_attack / "journal.json").read_text()); journal["events"][4]["previous_event_hash"] = "0" * 64; journal["events"][4]["event_hash"] = identity(journal["events"][4], "event_hash"); journal["journal_id"] = identity(journal, "journal_id"); (journal_attack / "journal.json").write_bytes(canonical(journal)); repair_outer(journal_attack); check("resigned_broken_journal_chain_rejected", rejected(journal_attack, job, compiled))
        path_target = base / "output-is-file"; path_target.write_text("occupied")
        try: build(compiled, job, path_target); file_target_accepted = True
        except ContractValidationError: file_target_accepted = False
        check("non_directory_output_target_fails_closed", not file_target_accepted and path_target.read_text() == "occupied")
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(row["passed"]) for row in checks); evidence = {"schema": "worldmodel.round642.fault-recovery-audit-idempotence-evidence.v1", "round": 642, "gate": 8, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate7_evidence_identity": json.loads((ROOT / "data/round-642-signed-export-terminal-status-evidence.json").read_text())["evidence_identity"], "audit_id": audit["audit_id"], "checkpoint_count": audit["checkpoint_count"], "controlled_failures_injected": 3, "successful_checkpoint_resumes": 1, "partial_outputs_published": 0, "idempotent_replay_preserved_existing_output": True, "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
