#!/usr/bin/env python3
"""Round 642 Gate 7 signed inference export and terminal-status Gauntlet."""
from __future__ import annotations

import hashlib
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from safetensors.torch import load as safe_load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_orchestrated_signed_export import EXPORT_FILES, SEED, inspect_signed_export_transaction
from src.platform_owned_multistep_training_loop import build_multistep_training_transaction
from src.platform_owned_training_job_runner import compile_preflight, run_job
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-signed-export-terminal-status-evidence.json"
PACKAGE = ROOT / "packages/round-642-signed-export-terminal-status"


def configure(job: Path) -> None:
    path = job.parent / "authorization-request.json"; request = json.loads(path.read_text()); request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); path.write_bytes(canonical(request))


def identity(value: dict, field: str) -> str: return hashlib.sha256(canonical({key: item for key, item in value.items() if key != field})).hexdigest()


def repair_manifests(package: Path) -> None:
    export_dir = package / "export"; export = json.loads((export_dir / "export.json").read_text()); files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in export_dir.iterdir() if path.name != "artifact_manifest.json"}; (export_dir / "artifact_manifest.json").write_bytes(canonical({"schema": "worldmodel.orchestrated-signed-inference-export-package.v1", "export_id": export["export_id"], "files": files})); journal = json.loads((package / "journal.json").read_text()); journal["journal_id"] = identity(journal, "journal_id"); (package / "journal.json").write_bytes(canonical(journal)); (package / "artifact_manifest.json").write_bytes(canonical({"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}))


def resign_semantic_attack(package: Path) -> None:
    export_path = package / "export/export.json"; export = json.loads(export_path.read_text()); unsigned = {key: value for key, value in export.items() if key not in {"signature_hex", "export_id"}}; export["signature_hex"] = Ed25519PrivateKey.from_private_bytes(SEED).sign(canonical(unsigned)).hex(); export["export_id"] = identity(export, "export_id"); export_path.write_bytes(canonical(export)); terminal_path = package / "terminal-status.json"; terminal = json.loads(terminal_path.read_text()); terminal["export_id"] = export["export_id"]; terminal["terminal_status_id"] = identity(terminal, "terminal_status_id"); terminal_path.write_bytes(canonical(terminal)); journal_path = package / "journal.json"; journal = json.loads(journal_path.read_text()); journal["events"][6]["output_identity"] = export["export_id"]; journal["events"][6]["event_hash"] = identity(journal["events"][6], "event_hash"); journal["events"][7].update({"input_identity": export["export_id"], "output_identity": terminal["terminal_status_id"], "previous_event_hash": journal["events"][6]["event_hash"]}); journal["events"][7]["event_hash"] = identity(journal["events"][7], "event_hash"); journal.update({"export_id": export["export_id"], "terminal_status_id": terminal["terminal_status_id"]}); journal["journal_id"] = identity(journal, "journal_id"); journal_path.write_bytes(canonical(journal)); repair_manifests(package)


def rejected(package: Path, job: Path, compiled: dict) -> bool:
    try: inspect_signed_export_transaction(package, job, compiled); return False
    except (ContractValidationError, KeyError, ValueError, RuntimeError): return True


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]; checks = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base); configure(job); compiled = compile_preflight(job); output = job.parent / "training-output"; result = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True, postfreeze_evaluation=True, signed_export=True); export = result["export"]; terminal = result["terminal_status"]; export_dir = output / "export"
        check("ed25519_signature_verifies", result["signature_verified"] is True and len(export["signature_hex"]) == 128)
        check("inference_payload_is_complete", set(result["export_package"]["files"]) == EXPORT_FILES and {"architecture.json", "inference-runtime.json", "calibration.json", "model-card.json", "evaluation-summary.json"} < EXPORT_FILES)
        check("selected_model_bytes_are_exact", (export_dir / "model.safetensors").read_bytes() == (output / "validation/selected-model.safetensors").read_bytes())
        check("selected_model_parameter_count_is_exact", sum(value.numel() for value in safe_load((export_dir / "model.safetensors").read_bytes()).values()) == 539698)
        check("complete_stage_evidence_is_bound", set(export["evidence_identity_by_stage"]) == {"preflight", "authorization", "intake", "sampler", "training_loop", "final_training_checkpoint", "selection", "selected_checkpoint", "calibration", "blind_prediction_set", "target_opening", "evaluation"})
        check("training_only_state_is_excluded", export["contains_optimizer_state"] is export["contains_rng_state"] is export["contains_sampler_state"] is False and not any("optimizer" in path.name or path.name in {"rng.json", "sampler.json"} for path in export_dir.iterdir()))
        check("export_contains_no_executable_payload", export["contains_executable_payloads"] is False and not any(path.suffix in {".py", ".pkl", ".pt", ".exe", ".dll"} for path in export_dir.iterdir()))
        card = json.loads((export_dir / "model-card.json").read_text()); check("model_card_status_is_non_deployable", export["readiness_status"] == card["readiness_status"] == "contract_probe_not_deployable")
        check("terminal_status_is_honest", terminal["status"] == "completed_contract_probe_not_deployable" and terminal["orchestration_completed"] is terminal["implementation_journey_accepted"] is True and terminal["authentic_external_training_accepted"] is terminal["authentic_external_evaluation_accepted"] is terminal["learned_quality_accepted"] is False)
        check("deployment_and_actuation_authority_absent", terminal["deployment_approved"] is terminal["physical_execution_authorized"] is export["deployment_approved"] is export["physical_execution_authorized"] is False)
        check("journal_reaches_exact_terminal_state", result["journal"]["completed_stages"][-2:] == ["export", "finalize"] and result["journal"]["next_stage"] is None and result["journal"]["status"] == terminal["status"])
        frozen_export_bytes = {name: (output / "export" / name).read_bytes() for name in EXPORT_FILES}; replay = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, scheduled_validation=True, postfreeze_evaluation=True, signed_export=True); check("same_input_export_is_byte_exact", replay["export"] == export and all((output / "export" / name).read_bytes() == value for name, value in frozen_export_bytes.items()))
        model_attack = base / "attack-model"; shutil.copytree(output, model_attack); path = model_attack / "export/model.safetensors"; path.write_bytes(path.read_bytes() + b"x"); repair_manifests(model_attack); check("model_payload_tampering_is_rejected", rejected(model_attack, job, compiled))
        signature_attack = base / "attack-signature"; shutil.copytree(output, signature_attack); value = json.loads((signature_attack / "export/export.json").read_text()); value["signature_hex"] = "0" * 128; (signature_attack / "export/export.json").write_bytes(canonical(value)); repair_manifests(signature_attack); check("signature_tampering_is_rejected", rejected(signature_attack, job, compiled))
        semantic = []
        for name, mutate in (("readiness", lambda value: value.update({"readiness_status": "production_ready"})), ("evidence", lambda value: value["evidence_identity_by_stage"].update({"evaluation": "0" * 64}))):
            target = base / ("attack-" + name); shutil.copytree(output, target); value = json.loads((target / "export/export.json").read_text()); mutate(value); (target / "export/export.json").write_bytes(canonical(value)); resign_semantic_attack(target); semantic.append(rejected(target, job, compiled))
        check("fully_resigned_readiness_and_evidence_attacks_rejected", all(semantic))
        authority = base / "attack-terminal-authority"; shutil.copytree(output, authority); value = json.loads((authority / "terminal-status.json").read_text()); value["deployment_approved"] = True; (authority / "terminal-status.json").write_bytes(canonical(value)); resign_semantic_attack(authority); check("fully_resigned_terminal_authority_attack_rejected", rejected(authority, job, compiled))
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(row["passed"]) for row in checks); evidence = {"schema": "worldmodel.round642.signed-export-terminal-status-evidence.v1", "round": 642, "gate": 7, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate6_evidence_identity": json.loads((ROOT / "data/round-642-frozen-calibration-blind-test-evidence.json").read_text())["evidence_identity"], "export_id": export["export_id"], "terminal_status_id": terminal["terminal_status_id"], "signature_verified": True, "readiness_status": export["readiness_status"], "terminal_status": terminal["status"], "contains_executable_payloads": False, "authentic_external_training_accepted": False, "authentic_external_evaluation_accepted": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
