#!/usr/bin/env python3
"""Round 642 Gate 6 selected-weight calibration and blind-test Gauntlet."""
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
from src.platform_owned_frozen_blind_evaluation import LIFECYCLE, inspect_frozen_blind_evaluation_transaction
from src.platform_owned_multistep_training_loop import build_multistep_training_transaction
from src.platform_owned_training_job_runner import compile_preflight, run_job
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-frozen-calibration-blind-test-evidence.json"
PACKAGE = ROOT / "packages/round-642-frozen-calibration-blind-test"


def configure(job: Path) -> None:
    path = job.parent / "authorization-request.json"; request = json.loads(path.read_text()); request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); path.write_bytes(canonical(request))


def identity(value: dict, field: str) -> str:
    return hashlib.sha256(canonical({key: item for key, item in value.items() if key != field})).hexdigest()


def resign(package: Path) -> None:
    path = package / "evaluation/frozen-blind-evaluation.json"; value = json.loads(path.read_text()); calibration = value["calibration"]; calibration["calibration_id"] = identity(calibration, "calibration_id"); predictions = value["prediction_set"]
    for row in predictions["rows"]: row["prediction_commitment"] = identity(row, "prediction_commitment")
    predictions["calibration_id"] = calibration["calibration_id"]; predictions["prediction_set_id"] = identity(predictions, "prediction_set_id"); opening = value["opening"]; opening["prediction_set_id"] = predictions["prediction_set_id"]; opening["opening_id"] = identity(opening, "opening_id"); metrics = value["metrics"]; metrics.update({"calibration_id": calibration["calibration_id"], "prediction_set_id": predictions["prediction_set_id"], "opening_id": opening["opening_id"]}); metrics["metrics_id"] = identity(metrics, "metrics_id")
    ids = [value["selection_id"], calibration["calibration_id"], predictions["prediction_set_id"], opening["opening_id"], metrics["metrics_id"]]; previous = value["selection_id"]
    for index, (stage, output) in enumerate(zip(LIFECYCLE, ids)):
        event = {"index": index, "stage": stage, "input_identity": previous, "output_identity": output, "previous_event_hash": value["events"][index - 1]["event_hash"] if index else value["selection_id"], "status": "committed"}; event["event_hash"] = hashlib.sha256(canonical(event)).hexdigest(); value["events"][index] = event; previous = output
    value["evaluation_id"] = identity(value, "evaluation_id"); path.write_bytes(canonical(value)); journal_path = package / "journal.json"; journal = json.loads(journal_path.read_text()); journal["events"][4]["output_identity"] = calibration["calibration_id"]; journal["events"][4]["event_hash"] = identity(journal["events"][4], "event_hash"); journal["events"][5].update({"input_identity": calibration["calibration_id"], "output_identity": value["evaluation_id"], "previous_event_hash": journal["events"][4]["event_hash"]}); journal["events"][5]["event_hash"] = identity(journal["events"][5], "event_hash"); journal.update({"calibration_id": calibration["calibration_id"], "evaluation_id": value["evaluation_id"]}); journal["journal_id"] = identity(journal, "journal_id"); journal_path.write_bytes(canonical(journal)); (package / "artifact_manifest.json").write_bytes(canonical({"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}))


def rejected(package: Path, job: Path, compiled: dict) -> bool:
    try: inspect_frozen_blind_evaluation_transaction(package, job, compiled); return False
    except (ContractValidationError, KeyError, ValueError, RuntimeError): return True


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]; checks = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base); configure(job); compiled = compile_preflight(job); output = job.parent / "training-output"; result = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True, postfreeze_evaluation=True); evaluation = result["evaluation"]; calibration = evaluation["calibration"]; predictions = evaluation["prediction_set"]; opening = evaluation["opening"]; metrics = evaluation["metrics"]
        check("selected_checkpoint_is_frozen", evaluation["selected_parameter_digest"] == result["selection"]["selected_parameter_digest"] and evaluation["checkpoint_mutations"] == 0)
        check("calibration_uses_calibration_role_only", calibration["role"] == "calibration" and len(calibration["rows"]) == 6 and all(row["causal_group_id"] == "round642-calibration-group" for row in calibration["rows"]))
        check("calibration_factor_is_finite_and_frozen", calibration["calibration_factor"] >= 1.0 and calibration["model_updates"] == calibration["checkpoint_mutations"] == 0)
        check("blind_predictions_precede_target_opening", predictions["targets_opened"] is False and len(predictions["rows"]) == 2 and evaluation["events"][2]["stage"] == "blind_predictions_committed" and evaluation["events"][3]["stage"] == "test_targets_opened_once")
        check("prediction_commitments_are_complete", all(row["prediction_commitment"] == identity(row, "prediction_commitment") for row in predictions["rows"]))
        check("test_targets_open_exactly_once", opening["test_open_count"] == evaluation["test_open_count"] == 1 and len(opening["rows"]) == 2)
        check("opened_targets_match_intake_commitments", {row["target_commitment"] for row in opening["rows"]} == {item["target_commitment"] for item in result["intake"]["blind_test_target_commitments"]})
        check("final_metrics_are_finite", metrics["test_state_rmse"] >= 0 and metrics["test_event_brier"] >= 0 and 0 <= metrics["test_calibrated_coverage"] <= 1 and metrics["valid_horizon_count"] == 6)
        check("outer_lifecycle_commits_calibration_and_blind_test", result["journal"]["completed_stages"][-2:] == ["calibrate", "blind_test"] and result["journal"]["next_stage"] == "export")
        check("no_postselection_learning_or_feedback", evaluation["model_updates_after_selection"] == metrics["model_updates_after_selection"] == 0 and evaluation["test_feedback_to_model"] is metrics["test_feedback_to_model"] is False)
        check("probe_cannot_claim_external_evaluation", evaluation["authentic_external_evaluation_accepted"] is evaluation["external_evaluation_performed"] is False and metrics["authentic_external_evaluation_accepted"] is False)
        replay = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True, postfreeze_evaluation=True); check("same_input_replay_is_deterministic", replay["evaluation"]["evaluation_id"] == evaluation["evaluation_id"] and replay["evaluation"] == evaluation)
        attacks = []
        for name, mutate in (
            ("prediction", lambda value: value["prediction_set"]["rows"][0]["predicted_state"][0].__setitem__(0, value["prediction_set"]["rows"][0]["predicted_state"][0][0] + 1.0)),
            ("calibration", lambda value: value["calibration"].update({"calibration_factor": value["calibration"]["calibration_factor"] + 1.0})),
            ("opening", lambda value: value["opening"]["rows"][0]["targets"][0].__setitem__(0, value["opening"]["rows"][0]["targets"][0][0] + 1.0)),
            ("reuse", lambda value: value["opening"].update({"test_open_count": 2})),
            ("claim", lambda value: value.update({"authentic_external_evaluation_accepted": True})),
        ):
            target = base / ("attack-" + name); shutil.copytree(output, target); value = json.loads((target / "evaluation/frozen-blind-evaluation.json").read_text()); mutate(value); (target / "evaluation/frozen-blind-evaluation.json").write_bytes(canonical(value)); resign(target); attacks.append(rejected(target, job, compiled))
        check("resigned_prediction_and_calibration_attacks_rejected", attacks[0] and attacks[1])
        check("resigned_opening_and_reuse_attacks_rejected", attacks[2] and attacks[3])
        check("resigned_claim_escalation_rejected", attacks[4])
        model_attack = base / "attack-selected-model"; shutil.copytree(output, model_attack); model_path = model_attack / "validation/selected-model.safetensors"; model_path.write_bytes(model_path.read_bytes() + b"x"); manifest = json.loads((model_attack / "artifact_manifest.json").read_text()); manifest["files"] = tree_hashes(model_attack); (model_attack / "artifact_manifest.json").write_bytes(canonical(manifest)); check("selected_model_substitution_rejected", rejected(model_attack, job, compiled))
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(row["passed"]) for row in checks); evidence = {"schema": "worldmodel.round642.frozen-calibration-blind-test-evidence.v1", "round": 642, "gate": 6, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate5_evidence_identity": json.loads((ROOT / "data/round-642-scheduled-validation-early-stop-evidence.json").read_text())["evidence_identity"], "evaluation_id": evaluation["evaluation_id"], "calibration_id": calibration["calibration_id"], "prediction_set_id": predictions["prediction_set_id"], "opening_id": opening["opening_id"], "test_state_rmse": metrics["test_state_rmse"], "test_event_brier": metrics["test_event_brier"], "test_calibrated_coverage": metrics["test_calibrated_coverage"], "test_open_count": 1, "model_updates_after_selection": 0, "authentic_external_evaluation_accepted": False, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
