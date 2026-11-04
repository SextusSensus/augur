#!/usr/bin/env python3
"""Round 642 Gate 2 real authorization/intake transaction Gauntlet."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_training_execution_authorization import PHRASE
from src.platform_owned_training_job_runner import compile_preflight
from src.platform_owned_transactional_orchestrator import build_authorization_intake_transaction, inspect_authorization_intake_transaction, tree_hashes

SOURCE_JOB = ROOT / "examples/round642_training_job/job.json"
SOURCE_REQUEST = ROOT / "examples/round642_training_job/authorization-request.json"
EVIDENCE = ROOT / "data/round-642-transactional-stage-orchestration-evidence.json"
PACKAGE = ROOT / "packages/round-642-transactional-stage-orchestration"


def fixture() -> dict:
    base = json.loads((ROOT / "examples/round639_revision_batch/batch.json").read_text())
    groups = []
    for index, role in enumerate(("train", "validation", "calibration", "test")):
        group = copy.deepcopy(base["causal_groups"][index % 2]); prefix = "round642-" + role
        group.update({"causal_group_id": prefix + "-group", "episode_id": prefix + "-episode", "environment_id": prefix + "-environment", "session_id": prefix + "-session", "source_id": prefix + "-source", "lifecycle_role": role}); groups.append(group)
    return {"schema": "worldmodel.external-causal-trajectory-dataset.v1", "dataset_id": "round642-transaction-probe-not-external-evidence", "source": {"provider": "round642-contract-probe", "license": "test-only", "collected_at_utc": "2026-08-18T12:00:00Z", "source_id": "round642-probe-source"}, "units": base["units"], "horizon_steps": base["horizon_steps"], "step_seconds": base["step_seconds"], "state_components": base["state_components"], "action_width": base["action_width"], "causal_groups": groups, "authority": {"declared_external": True, "repository_fixture": False, "training_executed": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}}


def materialize(base: Path) -> tuple[Path, Path]:
    bundle = base / "training-job"; bundle.mkdir(parents=True)
    dataset_path = bundle / "dataset.json"; dataset_path.write_bytes(canonical(fixture()))
    request = json.loads(SOURCE_REQUEST.read_text()); request["dataset"] = {"path": "dataset.json", "sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(), "bytes": dataset_path.stat().st_size, "declared_external": True, "repository_fixture": False}; request["training"]["maximum_optimizer_steps"] = 2; request["authorization"] = {"requested_by": "round642-contract-probe", "accepted_at_utc": "2026-08-18T12:00:00Z", "phrase": PHRASE, "permit_optimizer_steps": True, "permit_checkpoint_writes": True, "permit_blind_test": True}
    (bundle / "authorization-request.json").write_bytes(canonical(request)); (bundle / "job.json").write_bytes(SOURCE_JOB.read_bytes())
    return bundle / "job.json", dataset_path


def reseal(package: Path) -> None:
    journal_path = package / "journal.json"; journal = json.loads(journal_path.read_text()); identity = {key: value for key, value in journal.items() if key != "journal_id"}; journal["journal_id"] = hashlib.sha256(canonical(identity)).hexdigest(); journal_path.write_bytes(canonical(journal)); manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}; (package / "artifact_manifest.json").write_bytes(canonical(manifest))


def rejected(package: Path, job: Path) -> bool:
    try: inspect_authorization_intake_transaction(package, job, compile_preflight(job))
    except ContractValidationError: return True
    return False


def main() -> int:
    checks: list[dict[str, object]] = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, dataset = materialize(base); compiled = compile_preflight(job); output = job.parent / "training-output"; result = build_authorization_intake_transaction(compiled, job, output); journal = result["journal"]; events = journal["events"]
        check("two_real_stages_committed", journal["completed_stages"] == ["authorize", "intake"] and [item["stage"] for item in events] == ["authorize", "intake"])
        check("event_hash_chain_valid", events[0]["previous_event_hash"] == result["preflight"]["preflight_id"] and events[1]["previous_event_hash"] == events[0]["event_hash"])
        check("authorization_artifact_is_real", events[0]["output_identity"] == result["authorization"]["authorization_id"] and result["authorization"]["status"] == "authorized_for_bounded_external_execution")
        check("intake_artifact_is_real", events[1]["output_identity"] == result["intake"]["intake_id"] and result["intake"]["role_counts"] == {"train": 1, "validation": 1, "calibration": 1, "test": 1})
        check("blind_targets_remain_hidden", result["intake"]["blind_test_targets_exposed"] is False and len(result["intake"]["blind_test_target_commitments"]) == 2)
        check("next_stage_is_exact", journal["status"] == "paused_after_intake_gate2" and journal["next_stage"] == "sample_and_train")
        check("transaction_has_zero_execution", journal["optimizer_steps"] == journal["checkpoint_writes"] == 0 and journal["actual_training_executed"] is False)
        first_id = journal["journal_id"]; replay = build_authorization_intake_transaction(compiled, job, output)
        check("same_input_is_idempotent", replay["journal"]["journal_id"] == first_id and replay["journal"]["events"] == events)
        relocated = base / "relocated"; relocated_job, _ = materialize(relocated); relocated_compiled = compile_preflight(relocated_job); relocated_result = build_authorization_intake_transaction(relocated_compiled, relocated_job, relocated_job.parent / "training-output")
        check("transaction_deep_relocation_passes", relocated_result["journal"]["journal_id"] == first_id)
        def mutated(name: str, transform) -> bool:
            target = base / name; shutil.copytree(output, target); data = json.loads((target / "journal.json").read_text()); transform(data); (target / "journal.json").write_bytes(canonical(data)); reseal(target); return rejected(target, job)
        check("stage_skip_rejected", mutated("skip", lambda value: value["events"].pop(0)))
        check("stage_reorder_rejected", mutated("reorder", lambda value: value["events"].reverse()))
        check("stage_repeat_rejected", mutated("repeat", lambda value: value["events"].append(copy.deepcopy(value["events"][-1]))))
        check("broken_previous_hash_rejected", mutated("previous", lambda value: value["events"][1].update({"previous_event_hash": "0" * 64})))
        check("receipt_substitution_rejected", mutated("receipt", lambda value: value["events"][0].update({"output_identity": "0" * 64})))
        nested_results = []
        for name, relative in (("auth-tamper", "authorization/authorization.json"), ("intake-tamper", "intake/dataset_intake.json")):
            target = base / name; shutil.copytree(output, target); (target / relative).write_text("{}", encoding="utf-8"); manifest = json.loads((target / "artifact_manifest.json").read_text()); manifest["files"] = tree_hashes(target); (target / "artifact_manifest.json").write_bytes(canonical(manifest)); nested_results.append(rejected(target, job))
        check("nested_component_tampering_rejected", all(nested_results))
        original = dataset.read_bytes(); dataset.write_bytes(original + b" ")
        dataset_rejected = rejected(output, job); dataset.write_bytes(original)
        changed_job = json.loads(job.read_text()); changed_job["job_id"] = "changed"; changed_path = job.parent / "changed-job.json"; changed_path.write_bytes(canonical(changed_job))
        check("external_input_or_job_substitution_rejected", dataset_rejected and rejected(output, changed_path))
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {"schema": "worldmodel.round642.transactional-stage-orchestration-evidence.v1", "round": 642, "gate": 2, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate1_evidence_identity": json.loads((ROOT / "data/round-642-single-command-job-preflight-evidence.json").read_text())["evidence_identity"], "journal_id": first_id, "authorization_id": result["authorization"]["authorization_id"], "intake_id": result["intake"]["intake_id"], "completed_stages": ["authorize", "intake"], "next_stage": "sample_and_train", "authentic_external_dataset_claimed": False, "optimizer_steps": 0, "checkpoint_writes": 0, "actual_training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
