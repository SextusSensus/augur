#!/usr/bin/env python3
"""Round 642 Gate 1 single-command job/preflight Gauntlet."""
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
from src.platform_owned_training_job_runner import ROUND641_SEAL, STAGES, compile_preflight, inspect_job_output, run_job, validate_job

SOURCE = ROOT / "examples/round642_training_job/job.json"
REQUEST = ROOT / "examples/round641_execution_authorization/request.json"
PACKAGE = ROOT / "packages/round-642-training-job-preflight"
EVIDENCE = ROOT / "data/round-642-single-command-job-preflight-evidence.json"


def fixture() -> dict:
    base = json.loads((ROOT / "examples/round639_revision_batch/batch.json").read_text())
    groups = []
    for index, role in enumerate(("train", "validation", "calibration", "test")):
        source = copy.deepcopy(base["causal_groups"][index % 2]); prefix = "round642-" + role
        source.update({"causal_group_id": prefix + "-group", "episode_id": prefix + "-episode", "environment_id": prefix + "-environment", "session_id": prefix + "-session", "source_id": prefix + "-source", "lifecycle_role": role})
        groups.append(source)
    return {"schema": "worldmodel.external-causal-trajectory-dataset.v1", "dataset_id": "round642-contract-probe-not-external-evidence", "source": {"provider": "round642-contract-probe", "license": "test-only", "collected_at_utc": "2026-08-18T12:00:00Z", "source_id": "round642-probe-source"}, "units": base["units"], "horizon_steps": base["horizon_steps"], "step_seconds": base["step_seconds"], "state_components": base["state_components"], "action_width": base["action_width"], "causal_groups": groups, "authority": {"declared_external": True, "repository_fixture": False, "training_executed": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}}


def rejected(value: dict) -> bool:
    try:
        validate_job(value)
    except ContractValidationError:
        return True
    return False


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    blocked = compile_preflight(SOURCE)["preflight"]
    check("template_blocks_without_external_dataset", blocked["status"] == "blocked" and blocked["blockers"] == ["external_dataset_missing", "external_dataset_declaration_missing", "explicit_training_authorization_missing"])
    check("actionable_blocker_is_emitted", isinstance(blocked["required_action"], str) and "external dataset" in blocked["required_action"])
    check("zero_execution_at_preflight", blocked["optimizer_steps"] == blocked["checkpoint_writes"] == 0 and blocked["actual_training_executed"] is False)
    check("physical_authority_is_absent", not any(blocked[key] for key in ("hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")))
    check("named_entrypoint_exists", (ROOT / "run_platform_owned_training_job.py").is_file())
    raw = json.loads(SOURCE.read_text())
    changed = copy.deepcopy(raw); changed["authorization_request"] = str(REQUEST.resolve())
    check("absolute_authorization_path_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["authorization_request"] = "../escape.json"
    check("authorization_traversal_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["output_directory"] = str((ROOT / "escape").resolve())
    check("absolute_output_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["output_directory"] = "../escape"
    check("output_traversal_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["stages"] = list(reversed(STAGES))
    check("stage_reordering_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["round641_seal_identity"] = "0" * 64
    check("predecessor_substitution_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["authority"]["hardware_dispatch_permitted"] = True
    check("authority_escalation_rejected", rejected(changed))
    changed = copy.deepcopy(raw); changed["runner_id"] = "user-runner"
    check("runner_substitution_rejected", rejected(changed))
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job_dir = base / "examples/round642_training_job"; job_dir.mkdir(parents=True)
        dataset = job_dir / "external-trajectories.json"; dataset.write_bytes(canonical(fixture()))
        request = json.loads(REQUEST.read_text()); request["dataset"] = {"path": dataset.name, "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(), "bytes": dataset.stat().st_size, "declared_external": True, "repository_fixture": False}; request["training"].update({"maximum_optimizer_steps": 1, "microbatch_size": 1, "gradient_accumulation_steps": 1}); request["authorization"] = {"requested_by": "external-user", "accepted_at_utc": "2026-08-18T12:00:00Z", "phrase": PHRASE, "permit_optimizer_steps": True, "permit_checkpoint_writes": True, "permit_blind_test": True}
        request_path = job_dir / "authorization-request.json"; request_path.write_text(json.dumps(request), encoding="utf-8")
        job_path = job_dir / "job.json"; job_path.write_text(SOURCE.read_text(), encoding="utf-8")
        ready = compile_preflight(job_path)["preflight"]
        check("content_bound_authorized_job_reaches_ready", ready["status"] == "ready_for_transactional_execution" and not ready["blockers"] and ready["phase"] == "gate1_preflight_only")
        completed = subprocess.run([sys.executable, str(ROOT / "run_platform_owned_training_job.py"), "--job", str(job_path)], cwd=base, capture_output=True, text=True, timeout=120)
        output = job_dir / "training-output"; inspected = inspect_job_output(output, job_path) if completed.returncode == 0 else None
        if completed.returncode != 0:
            raise RuntimeError("runner failed: " + completed.stdout + completed.stderr)
        check("cli_relocation_and_atomic_package_pass", inspected is not None and inspected["preflight"]["preflight_id"] == ready["preflight_id"] and json.loads(completed.stdout)["status"] == "ready_for_transactional_execution")
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
        copied = base / "tampered"; shutil.copytree(output, copied); (copied / "preflight.json").write_text("{}", encoding="utf-8")
        try: inspect_job_output(copied, job_path); tamper = False
        except ContractValidationError: tamper = True
        check("output_package_tampering_rejected", tamper)
    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {"schema": "worldmodel.round642.single-command-job-preflight-evidence.v1", "round": 642, "gate": 1, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round641_seal_identity": ROUND641_SEAL, "blocked_template_preflight_id": blocked["preflight_id"], "authorized_probe_preflight_id": ready["preflight_id"], "authorized_probe_phase": "gate1_preflight_only", "actual_training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16:
        raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
