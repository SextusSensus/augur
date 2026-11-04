#!/usr/bin/env python3
"""Round 642 Gate 5 real scheduled-validation and selection Gauntlet."""
from __future__ import annotations

import copy
import hashlib
import json
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

from safetensors.torch import load as safe_load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_bounded_optimizer_step import parameter_digest
from src.platform_owned_multistep_training_loop import build_multistep_training_transaction
from src.platform_owned_scheduled_validation import inspect_scheduled_validation_transaction, select
from src.platform_owned_training_job_runner import compile_preflight, run_job
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-scheduled-validation-early-stop-evidence.json"
PACKAGE = ROOT / "packages/round-642-scheduled-validation-early-stop"


def configure(job: Path) -> None:
    request_path = job.parent / "authorization-request.json"
    request = json.loads(request_path.read_text())
    request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2})
    request_path.write_bytes(canonical(request))


def resign(package: Path) -> None:
    selection_path = package / "validation/selection.json"
    selection = json.loads(selection_path.read_text())
    selection["selection_id"] = hashlib.sha256(canonical({key: value for key, value in selection.items() if key != "selection_id"})).hexdigest()
    selection_path.write_bytes(canonical(selection))
    journal_path = package / "journal.json"; journal = json.loads(journal_path.read_text()); journal["events"][3]["output_identity"] = selection["selection_id"]
    journal["events"][3]["event_hash"] = hashlib.sha256(canonical({key: value for key, value in journal["events"][3].items() if key != "event_hash"})).hexdigest()
    journal["journal_id"] = hashlib.sha256(canonical({key: value for key, value in journal.items() if key != "journal_id"})).hexdigest(); journal_path.write_bytes(canonical(journal))
    manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}
    (package / "artifact_manifest.json").write_bytes(canonical(manifest))


def rejected(package: Path, job: Path, compiled: dict) -> bool:
    try: inspect_scheduled_validation_transaction(package, job, compiled); return False
    except (ContractValidationError, KeyError, ValueError, RuntimeError): return True


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]
    checks: list[dict[str, object]] = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base); configure(job); compiled = compile_preflight(job); output = job.parent / "training-output"; result = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True); selection = result["selection"]; loop = result["loop"]
        validation_ids = [group["causal_group_id"] for group in result["intake"]["public_groups"] if group["lifecycle_role"] == "validation"]
        check("validation_runs_at_initial_and_periodic_checkpoints", selection["candidate_count"] == loop["optimizer_steps_completed"] + 1 == loop["validation_evaluations"])
        check("metrics_are_finite_real_seven_term_losses", all(row["metric"] == "seven_term_total_loss" and isinstance(row["value"], float) and row["finite"] for row in selection["candidates"]))
        check("only_validation_groups_are_read", selection["validation_causal_group_ids"] == validation_ids and all(row["causal_group_ids"] == validation_ids and row["lifecycle_role"] == "validation" for row in selection["candidates"]))
        check("train_calibration_and_test_metrics_are_unread", selection["train_metric_reads"] == selection["calibration_metric_reads"] == selection["test_metric_reads"] == 0 and selection["blind_test_targets_opened"] is False)
        expected = min(selection["candidates"], key=lambda row: (row["value"], row["checkpoint_sequence"]))
        check("minimum_validation_checkpoint_is_selected", selection["selected_checkpoint_id"] == expected["checkpoint_id"] and selection["selected_checkpoint_sequence"] == expected["checkpoint_sequence"])
        plateau = copy.deepcopy(selection["candidates"])
        for row in plateau: row["value"] = plateau[0]["value"]
        plateau_selection = select(plateau, selection["authorization_id"], selection["intake_id"], selection["evidence_classification"], validation_ids)
        check("early_stop_policy_is_preregistered_and_applied", selection["policy"]["patience_evaluations"] == 2 and loop["early_stop_triggered"] == selection["early_stop_triggered"] and plateau_selection["early_stop_triggered"] is True and plateau_selection["stale_evaluations"] == 2)
        check("selected_model_is_exact_and_immutable", parameter_digest(result["selected_model"]) == selection["selected_parameter_digest"] and selection["checkpoint_mutations_during_selection"] == 0)
        check("lifecycle_journal_commits_validation", result["journal"]["completed_stages"][-1] == "validate_and_select" and result["journal"]["next_stage"] == "calibrate")
        checkpoint_hashes = [hashlib.sha256((output / "checkpoints" / f"{index:06d}" / "model.safetensors").read_bytes()).hexdigest() for index in range(1, loop["checkpoint_writes"] + 1)]
        inspect_scheduled_validation_transaction(output, job, compiled)
        check("reinspection_does_not_mutate_checkpoints", checkpoint_hashes == [hashlib.sha256((output / "checkpoints" / f"{index:06d}" / "model.safetensors").read_bytes()).hexdigest() for index in range(1, loop["checkpoint_writes"] + 1)])
        replay = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True)
        check("same_input_replay_is_deterministic", replay["selection"]["selection_id"] == selection["selection_id"] and replay["loop"]["loop_id"] == loop["loop_id"])
        check("evidence_cannot_self_promote", selection["evidence_classification"] == "contract_probe" and selection["authentic_external_training_accepted"] is False and selection["external_evaluation_performed"] is False)
        attacks = []
        for name, mutate in (
            ("metric", lambda value: value["candidates"][0].update({"value": value["candidates"][0]["value"] + 1.0})),
            ("role", lambda value: value["candidates"][0].update({"lifecycle_role": "train"})),
            ("policy", lambda value: value["policy"].update({"patience_evaluations": 1})),
            ("claim", lambda value: value.update({"authentic_external_training_accepted": True})),
        ):
            target = base / ("attack-" + name); shutil.copytree(output, target); value = json.loads((target / "validation/selection.json").read_text()); mutate(value); (target / "validation/selection.json").write_bytes(canonical(value)); resign(target); attacks.append(rejected(target, job, compiled))
        check("resigned_metric_tampering_is_rejected", attacks[0])
        check("resigned_role_and_policy_tampering_are_rejected", attacks[1] and attacks[2])
        check("resigned_claim_escalation_is_rejected", attacks[3])
        selected_attack = base / "attack-selected-model"; shutil.copytree(output, selected_attack); path = selected_attack / "validation/selected-model.safetensors"; path.write_bytes(path.read_bytes() + b"x"); manifest = json.loads((selected_attack / "artifact_manifest.json").read_text()); manifest["files"] = tree_hashes(selected_attack); (selected_attack / "artifact_manifest.json").write_bytes(canonical(manifest))
        check("selected_model_tampering_is_rejected", rejected(selected_attack, job, compiled))
        tensors_attack = base / "attack-validation-tensors"; shutil.copytree(output, tensors_attack); tensors = json.loads((tensors_attack / "validation/tensors.json").read_text()); tensors["group_ids"][0] = "forged-test-group"; (tensors_attack / "validation/tensors.json").write_bytes(canonical(tensors)); manifest = json.loads((tensors_attack / "artifact_manifest.json").read_text()); manifest["files"] = tree_hashes(tensors_attack); (tensors_attack / "artifact_manifest.json").write_bytes(canonical(manifest))
        check("validation_tensor_substitution_is_rejected", rejected(tensors_attack, job, compiled))
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(item["passed"]) for item in checks); evidence = {"schema": "worldmodel.round642.scheduled-validation-early-stop-evidence.v1", "round": 642, "gate": 5, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate4_evidence_identity": json.loads((ROOT / "data/round-642-periodic-checkpoint-exact-resume-evidence.json").read_text())["evidence_identity"], "selection_id": selection["selection_id"], "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_checkpoint_sequence": selection["selected_checkpoint_sequence"], "validation_evaluations": selection["candidate_count"], "early_stop_triggered": selection["early_stop_triggered"], "authentic_external_optimizer_steps": 0, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
