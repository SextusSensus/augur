#!/usr/bin/env python3
"""Round 642 Gate 4 periodic checkpoint and whole-job resume Gauntlet."""
from __future__ import annotations

import hashlib
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from safetensors.torch import load as safe_load

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_job_checkpoint_resume import inspect_checkpoint, restore_checkpoint
from src.platform_owned_multistep_training_loop import build_multistep_training_transaction, inspect_multistep_training_transaction
from src.platform_owned_training_job_runner import compile_preflight, run_job

EVIDENCE = ROOT / "data/round-642-periodic-checkpoint-exact-resume-evidence.json"
PACKAGE = ROOT / "packages/round-642-periodic-checkpoint-exact-resume"


def configure(job: Path) -> None:
    request_path = job.parent / "authorization-request.json"; request = json.loads(request_path.read_text()); request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); request_path.write_bytes(canonical(request))


def main() -> int:
    materialize = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py"))["materialize"]
    checks: list[dict[str, object]] = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base); configure(job); compiled = compile_preflight(job); output = job.parent / "training-output"; uninterrupted = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True); recovery = job.parent / "training-output.recovery"; loop = uninterrupted["loop"]; checkpoints = uninterrupted["checkpoints"]
        check("checkpoint_written_after_every_step", loop["checkpoint_writes"] == 2 and len(checkpoints) == 2 and len(loop["checkpoint_ids"]) == 2)
        check("checkpoint_parent_chain_is_exact", checkpoints[0]["metadata"]["parent_checkpoint_id"] != checkpoints[0]["metadata"]["checkpoint_id"] and checkpoints[1]["metadata"]["parent_checkpoint_id"] == checkpoints[0]["metadata"]["checkpoint_id"])
        check("checkpoint_payloads_are_nonexecutable", all(set(item["package"]["files"]) == {"model.safetensors", "optimizer.safetensors", "optimizer.json", "sampler.json", "rng.json", "checkpoint.json"} for item in checkpoints))
        check("model_and_optimizer_payloads_complete", all(sum(value.numel() for value in safe_load((output / "checkpoints" / f"{index:06d}" / "model.safetensors").read_bytes()).values()) == 539698 and len(safe_load((output / "checkpoints" / f"{index:06d}" / "optimizer.safetensors").read_bytes())) > 0 for index in (1, 2)))
        check("recovery_sidecar_is_durable", all((recovery / f"{index:06d}/checkpoint.json").is_file() and (recovery / f"resume-{index:06d}.json").is_file() for index in (1, 2)))
        uninterrupted_model = loop["final_parameter_digest"]; uninterrupted_sampler = loop["final_sampler_state"]; uninterrupted_steps = loop["step_records"]; uninterrupted_ids = loop["checkpoint_ids"]
        resumed = build_multistep_training_transaction(compiled, job, output, write_periodic_checkpoints=True, resume_checkpoint=recovery / "000001")
        check("resumed_final_model_is_exact", resumed["loop"]["final_parameter_digest"] == uninterrupted_model)
        check("resumed_sampler_is_exact", resumed["loop"]["final_sampler_state"] == uninterrupted_sampler)
        check("resumed_step_records_are_exact", resumed["loop"]["step_records"] == uninterrupted_steps)
        check("resumed_checkpoint_chain_is_exact", resumed["loop"]["checkpoint_ids"] == uninterrupted_ids and resumed["checkpoints"][-1]["metadata"]["optimizer_digest"] == checkpoints[-1]["metadata"]["optimizer_digest"])
        check("resume_lineage_is_explicit", resumed["loop"]["resumed_from_checkpoint_id"] == uninterrupted_ids[0] and resumed["journal"]["status"] == "paused_after_checkpoint_resume_gate4")
        check("resume_does_not_escalate_evidence", resumed["loop"]["contract_probe_checkpoint_writes"] == 2 and resumed["loop"]["authentic_external_checkpoint_writes"] == resumed["loop"]["authentic_external_optimizer_steps"] == 0)
        inspected = inspect_multistep_training_transaction(output, job, compiled)
        check("resumed_output_reinspection_passes", inspected["loop"]["final_parameter_digest"] == uninterrupted_model)
        completed = subprocess.run([sys.executable, str(ROOT / "run_platform_owned_training_job.py"), "--job", str(job), "--resume-checkpoint", str(recovery / "000001")], cwd=base, capture_output=True, text=True, timeout=300); payload = json.loads(completed.stdout) if completed.returncode == 0 else {}
        check("single_command_resume_passes", payload.get("checkpoint_writes") == 2 and payload.get("resumed_from_checkpoint_id") == uninterrupted_ids[0])
        context = {key: loop[key] for key in ("authorization_id", "intake_id", "sampler_plan_id", "evidence_classification")}; architecture = json.loads((output / "training/architecture.json").read_text())
        try: restore_checkpoint(recovery / "000001", architecture, context, minimum_sequence=2); rollback = False
        except ContractValidationError: rollback = True
        check("rollback_checkpoint_rejected", rollback)
        try: run_job(job, base / "outside-checkpoint"); outside = False
        except ContractValidationError: outside = True
        check("outside_recovery_checkpoint_rejected", outside)
        attacks = []
        for name in ("model.safetensors", "optimizer.safetensors", "sampler.json", "rng.json"):
            target = base / ("tampered-" + name.replace(".", "-")); shutil.copytree(recovery / "000001", target); path = target / name; path.write_bytes(path.read_bytes() + b"x")
            try: restore_checkpoint(target, architecture, context); accepted = True
            except ContractValidationError: accepted = False
            attacks.append(not accepted)
        changed_context = dict(context); changed_context["authorization_id"] = "0" * 64
        try: inspect_checkpoint(recovery / "000001", changed_context, architecture); context_accepted = True
        except ContractValidationError: context_accepted = False
        check("payload_and_lineage_tampering_rejected", all(attacks) and not context_accepted)
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(item["passed"]) for item in checks); evidence = {"schema": "worldmodel.round642.periodic-checkpoint-exact-resume-evidence.v1", "round": 642, "gate": 4, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate3_evidence_identity": json.loads((ROOT / "data/round-642-bounded-multistep-optimizer-loop-evidence.json").read_text())["evidence_identity"], "uninterrupted_final_parameter_digest": uninterrupted_model, "resumed_final_parameter_digest": resumed["loop"]["final_parameter_digest"], "checkpoint_ids": uninterrupted_ids, "checkpoint_writes": 2, "contract_probe_checkpoint_writes": 2, "external_candidate_checkpoint_writes": 0, "authentic_external_checkpoint_writes": 0, "authentic_external_optimizer_steps": 0, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
