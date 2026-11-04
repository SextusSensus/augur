#!/usr/bin/env python3
"""Round 642 Gate 9 clean installed-tree zero-code journey Gauntlet."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.independent_round642_journey_acceptance import INPUT_FILES, build_acceptance, compile_acceptance, inspect_acceptance
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-independent-clean-installed-journey-evidence.json"
PACKAGE = ROOT / "packages/round-642-independent-clean-installed-journey"
BUILD = ROOT / "build-round640-gate10-ninja"


def rejected(observation: dict, output: Path) -> bool:
    try: compile_acceptance(observation, output); return False
    except (ContractValidationError, KeyError, ValueError, RuntimeError): return True


def repair_outer(output: Path) -> None:
    journal = json.loads((output / "journal.json").read_text()); (output / "artifact_manifest.json").write_bytes(canonical({"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(output)}))


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]; checks = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); install = base / "clean-install"; installed = subprocess.run(["cmake", "--install", str(BUILD), "--prefix", str(install)], cwd=base, capture_output=True, text=True, timeout=300)
        seed_job, _ = materialize(base / "seed"); workspace = base / "company-workspace"; workspace.mkdir(); dataset_source = seed_job.parent / "dataset.json"; shutil.copy2(dataset_source, workspace / "dataset.json"); request = json.loads((seed_job.parent / "authorization-request.json").read_text()); request["dataset"]["path"] = "dataset.json"; request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); (workspace / "authorization-request.json").write_bytes(canonical(request)); shutil.copy2(seed_job, workspace / "job.json")
        files_before = sorted(path.name for path in workspace.iterdir()); check("workspace_has_only_three_declarative_inputs", files_before == INPUT_FILES and not any(path.suffix == ".py" for path in workspace.iterdir()))
        command = install / "bin/run_platform_owned_training_job.py"; runtime = install / "share/worldmodel/round642/runtime"; python_runtime = install / "share/worldmodel/python/src"; check("fresh_installed_command_and_runtime_are_self_contained", installed.returncode == 0 and command.is_file() and all((runtime / name).is_file() for name in ("builtin_architecture.json", "revision_objective.json", "tensorizer.json")) and (python_runtime / "platform_owned_fault_recovery_audit.py").is_file())
        environment = dict(os.environ); environment.pop("PYTHONPATH", None); completed = subprocess.run([sys.executable, str(command), "--job", "job.json"], cwd=workspace, env=environment, capture_output=True, text=True, timeout=300); stdout = json.loads(completed.stdout) if completed.returncode == 0 else {}
        observation = {"schema": "worldmodel.independent-installed-journey-observation.v1", "command_relative_path": "bin/run_platform_owned_training_job.py", "job_relative_path": "job.json", "output_relative_path": "training-output", "workspace_files_before": files_before, "caller_pythonpath_set": False, "user_source_file_count": 0, "returncode": completed.returncode, "stdout": stdout, "stderr_empty": completed.stderr == "", "installed_runtime_files_present": True}; output = workspace / "training-output"; acceptance = build_acceptance(observation, output, PACKAGE)["acceptance"]
        check("installed_command_completes_full_journey", completed.returncode == 0 and stdout.get("terminal_status") == "completed_contract_probe_not_deployable" and stdout.get("audit_id") == acceptance["audit_id"])
        check("all_implementation_requirements_are_accepted", acceptance["implementation_requirements_passed"] == acceptance["implementation_requirements_total"] == 13)
        check("all_external_evidence_requirements_remain_open", acceptance["external_evidence_requirements_passed"] == 0 and acceptance["external_evidence_requirements_total"] == 7)
        check("implementation_and_product_verdicts_are_separate", acceptance["implementation_verdict"] == "clean_installed_zero_code_journey_accepted" and acceptance["full_product_evidence_verdict"] == "not_accepted_authentic_external_evidence_missing")
        check("signature_model_and_audit_are_independently_bound", acceptance["export_id"] == stdout["export_id"] and acceptance["audit_id"] == stdout["audit_id"] and acceptance["journal_id"] == stdout["journal_id"])
        check("output_contains_no_user_source", not any(path.suffix == ".py" for path in output.rglob("*")))
        check("probe_cannot_gain_deployment_authority", acceptance["deployment_approved"] is acceptance["physical_execution_authorized"] is acceptance["authentic_external_training_accepted"] is acceptance["authentic_external_evaluation_accepted"] is False)
        changed = copy.deepcopy(observation); changed["caller_pythonpath_set"] = True; check("caller_pythonpath_dependency_claim_is_rejected", rejected(changed, output))
        changed = copy.deepcopy(observation); changed["user_source_file_count"] = 1; check("user_source_file_claim_is_rejected", rejected(changed, output))
        signature_attack = base / "signature-attack"; shutil.copytree(output, signature_attack); export_path = signature_attack / "export/export.json"; value = json.loads(export_path.read_text()); value["signature_hex"] = "0" * 128; export_path.write_bytes(canonical(value)); repair_outer(signature_attack); check("independent_signature_tampering_is_rejected", rejected(observation, signature_attack))
        journal_attack = base / "journal-attack"; shutil.copytree(output, journal_attack); journal_path = journal_attack / "journal.json"; value = json.loads(journal_path.read_text()); value["events"][3]["previous_event_hash"] = "0" * 64; value["events"][3]["event_hash"] = hashlib.sha256(canonical({key: item for key, item in value["events"][3].items() if key != "event_hash"})).hexdigest(); value["journal_id"] = hashlib.sha256(canonical({key: item for key, item in value.items() if key != "journal_id"})).hexdigest(); journal_path.write_bytes(canonical(value)); repair_outer(journal_attack); check("independent_broken_journal_is_rejected", rejected(observation, journal_attack))
        acceptance_attack = base / "acceptance-attack"; shutil.copytree(PACKAGE, acceptance_attack); path = acceptance_attack / "installed_journey_acceptance.json"; value = json.loads(path.read_text()); value["full_product_evidence_verdict"] = "accepted"; path.write_bytes(canonical(value))
        try: inspect_acceptance(acceptance_attack, observation, output); escalation = True
        except ContractValidationError: escalation = False
        check("acceptance_verdict_escalation_is_rejected", not escalation)
        replay = base / "acceptance-replay"; replay_result = build_acceptance(observation, output, replay); check("acceptance_replay_is_byte_exact", replay_result["acceptance"] == acceptance and all((PACKAGE / name).read_bytes() == (replay / name).read_bytes() for name in ("installed_journey_acceptance.json", "artifact_manifest.json")))
        copied_workspace = base / "deep/relocated/company"; copied_workspace.parent.mkdir(parents=True); shutil.copytree(workspace, copied_workspace); copied_output = copied_workspace / "training-output"; check("independent_output_verification_survives_relocation", compile_acceptance(observation, copied_output)["acceptance_id"] == acceptance["acceptance_id"])
    passed = sum(bool(row["passed"]) for row in checks); evidence = {"schema": "worldmodel.round642.independent-clean-installed-journey-evidence.v1", "round": 642, "gate": 9, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate8_evidence_identity": json.loads((ROOT / "data/round-642-fault-recovery-audit-idempotence-evidence.json").read_text())["evidence_identity"], "acceptance_id": acceptance["acceptance_id"], "implementation_verdict": acceptance["implementation_verdict"], "full_product_evidence_verdict": acceptance["full_product_evidence_verdict"], "implementation_requirements_passed": 13, "external_evidence_requirements_passed": 0, "workspace_input_files": 3, "user_source_file_count": 0, "caller_pythonpath_set": False, "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
