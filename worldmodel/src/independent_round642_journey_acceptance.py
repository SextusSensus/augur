"""Independent acceptance of a clean installed-tree Round 642 journey."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from safetensors.torch import load as safe_load

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

INPUT_FILES = ["authorization-request.json", "dataset.json", "job.json"]


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: raise ContractValidationError("independent journey input is unreadable") from exc
    reject(not isinstance(value, dict), "independent journey root differs"); return value


def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()
def identity(value: Mapping[str, Any], field: str) -> str: return hashlib.sha256(canonical({key: item for key, item in value.items() if key != field})).hexdigest()


def package_files(root: Path) -> dict[str, str]: return {path.relative_to(root).as_posix(): sha(path) for path in sorted(root.rglob("*")) if path.is_file() and path.name != "artifact_manifest.json"}


def compile_acceptance(observation: Mapping[str, Any], output: Path) -> dict[str, Any]:
    required = {"schema", "command_relative_path", "job_relative_path", "output_relative_path", "workspace_files_before", "caller_pythonpath_set", "user_source_file_count", "returncode", "stdout", "stderr_empty", "installed_runtime_files_present"}; reject(set(observation) != required or observation.get("schema") != "worldmodel.independent-installed-journey-observation.v1", "independent journey observation differs")
    reject(observation.get("command_relative_path") != "bin/run_platform_owned_training_job.py" or observation.get("job_relative_path") != "job.json" or observation.get("output_relative_path") != "training-output", "independent journey command differs"); reject(observation.get("workspace_files_before") != INPUT_FILES or observation.get("caller_pythonpath_set") is not False or observation.get("user_source_file_count") != 0 or observation.get("returncode") != 0 or observation.get("stderr_empty") is not True or observation.get("installed_runtime_files_present") is not True, "independent journey execution differs")
    stdout = observation.get("stdout"); reject(not isinstance(stdout, dict) or stdout.get("terminal_status") != "completed_contract_probe_not_deployable" or stdout.get("signature_verified") is not True or stdout.get("audit_checkpoint_count") != 2, "independent journey stdout differs")
    manifest, journal = load(output / "artifact_manifest.json"), load(output / "journal.json"); reject(manifest != {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal.get("journal_id"), "files": package_files(output)}, "independent journey manifest differs"); reject(journal.get("journal_id") != identity(journal, "journal_id") or journal.get("completed_stages") != ["authorize", "intake", "sample_and_train", "validate_and_select", "calibrate", "blind_test", "export", "finalize"] or journal.get("next_stage") is not None, "independent journey lifecycle differs")
    events = journal.get("events"); reject(not isinstance(events, list) or len(events) != 8, "independent journey event count differs"); previous = load(output / "job.json")
    previous_hash = events[0].get("previous_event_hash")
    for index, event in enumerate(events):
        reject(event.get("index") != index or event.get("status") != "committed" or (index and event.get("previous_event_hash") != events[index - 1]["event_hash"]) or event.get("event_hash") != identity(event, "event_hash"), "independent journey event chain differs")
    export_dir = output / "export"; export = load(export_dir / "export.json"); unsigned = {key: value for key, value in export.items() if key not in {"signature_hex", "export_id"}}; reject(export.get("export_id") != identity(export, "export_id"), "independent journey export identity differs")
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(export["public_key_hex"])).verify(bytes.fromhex(export["signature_hex"]), canonical(unsigned))
    except Exception as exc: raise ContractValidationError("independent journey signature differs") from exc
    reject(export.get("payload_sha256") != {name: sha(export_dir / name) for name in export["payload_sha256"]} or export.get("readiness_status") != "contract_probe_not_deployable" or export.get("contains_executable_payloads") is not False or export.get("contains_optimizer_state") is not False or export.get("contains_rng_state") is not False or export.get("contains_sampler_state") is not False, "independent journey export boundary differs")
    try: model = safe_load((export_dir / "model.safetensors").read_bytes())
    except Exception as exc: raise ContractValidationError("independent journey model differs") from exc
    reject(sum(value.numel() for value in model.values()) != 539698, "independent journey parameter count differs")
    terminal, audit = load(output / "terminal-status.json"), load(output / "audit/fault-recovery-audit.json"); reject(terminal.get("terminal_status_id") != identity(terminal, "terminal_status_id") or terminal.get("export_id") != export["export_id"] or terminal.get("status") != "completed_contract_probe_not_deployable", "independent journey terminal differs"); reject(audit.get("audit_id") != identity(audit, "audit_id") or audit.get("journal_id") != journal["journal_id"] or audit.get("checkpoint_count") != 2, "independent journey audit differs")
    reject(any(path.suffix == ".py" for path in output.rglob("*")) or any(path.name in {"optimizer.safetensors", "rng.json", "sampler.json"} for path in export_dir.iterdir()), "independent journey output contains forbidden user or training payload")
    implementation = {"installed_command_bootstraps_without_pythonpath": True, "three_file_declarative_input_only": True, "zero_user_source_files": True, "authorization_and_intake_complete": True, "bounded_optimizer_and_checkpoint_complete": True, "validation_selection_complete": True, "calibration_and_single_use_blind_test_complete": True, "signed_inference_export_complete": True, "terminal_status_complete": True, "fault_recovery_audit_complete": True, "manifest_and_event_chain_verified_independently": True, "selected_model_payload_verified_independently": True, "probe_status_cannot_self_promote": True}
    external = {"authentic_external_dataset_training": False, "independent_external_heldout_evaluation": False, "learned_quality_accepted": False, "production_release_signer": False, "real_hardware_safety_validation": False, "deployment_approval": False, "physical_execution_authority": False}
    record = {"schema": "worldmodel.independent-round642-installed-journey-acceptance.v1", "observation_sha256": hashlib.sha256(canonical(dict(observation))).hexdigest(), "journal_id": journal["journal_id"], "export_id": export["export_id"], "terminal_status_id": terminal["terminal_status_id"], "audit_id": audit["audit_id"], "implementation_requirements": implementation, "implementation_requirements_passed": sum(implementation.values()), "implementation_requirements_total": len(implementation), "external_evidence_requirements": external, "external_evidence_requirements_passed": sum(external.values()), "external_evidence_requirements_total": len(external), "implementation_verdict": "clean_installed_zero_code_journey_accepted", "full_product_evidence_verdict": "not_accepted_authentic_external_evidence_missing", "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; record["acceptance_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record


def build_acceptance(observation: Mapping[str, Any], output: Path, package: Path) -> dict[str, Any]:
    record = compile_acceptance(observation, output); package.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=package.parent, prefix=package.name + ".tmp-") as directory:
        temporary = Path(directory); artifact = temporary / "installed_journey_acceptance.json"; artifact.write_bytes(canonical(record)); manifest = {"schema": "worldmodel.independent-round642-installed-journey-acceptance-package.v1", "acceptance_id": record["acceptance_id"], "files": {artifact.name: sha(artifact)}}; (temporary / "artifact_manifest.json").write_bytes(canonical(manifest));
        if package.exists(): shutil.rmtree(package)
        shutil.copytree(temporary, package)
    return inspect_acceptance(package, observation, output)


def inspect_acceptance(package: Path, observation: Mapping[str, Any], output: Path) -> dict[str, Any]:
    manifest, record = load(package / "artifact_manifest.json"), load(package / "installed_journey_acceptance.json"); expected = compile_acceptance(observation, output); reject(manifest != {"schema": "worldmodel.independent-round642-installed-journey-acceptance-package.v1", "acceptance_id": record.get("acceptance_id"), "files": {"installed_journey_acceptance.json": sha(package / "installed_journey_acceptance.json")}} or record != expected, "independent journey acceptance package differs"); return {"package": manifest, "acceptance": record}


__all__ = ["INPUT_FILES", "build_acceptance", "compile_acceptance", "inspect_acceptance"]
