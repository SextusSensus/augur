#!/usr/bin/env python3
"""Round 642 Gate 3 accumulated multistep optimizer-loop Gauntlet."""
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
from src.platform_owned_bounded_optimizer_step import learning_rate
from src.platform_owned_multistep_training_loop import build_multistep_training_transaction, inspect_multistep_training_transaction
from src.platform_owned_training_job_runner import compile_preflight
from src.platform_owned_transactional_orchestrator import tree_hashes

EVIDENCE = ROOT / "data/round-642-bounded-multistep-optimizer-loop-evidence.json"
PACKAGE = ROOT / "packages/round-642-bounded-multistep-optimizer-loop"


def reseal(package: Path) -> None:
    loop_path = package / "training/loop.json"; loop = json.loads(loop_path.read_text()); loop["loop_id"] = hashlib.sha256(canonical({key: value for key, value in loop.items() if key != "loop_id"})).hexdigest(); loop_path.write_bytes(canonical(loop))
    journal_path = package / "journal.json"; journal = json.loads(journal_path.read_text()); journal["events"][2]["output_identity"] = loop["loop_id"]; event = journal["events"][2]; event["event_hash"] = hashlib.sha256(canonical({key: value for key, value in event.items() if key != "event_hash"})).hexdigest(); journal["journal_id"] = hashlib.sha256(canonical({key: value for key, value in journal.items() if key != "journal_id"})).hexdigest(); journal_path.write_bytes(canonical(journal)); manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(package)}; (package / "artifact_manifest.json").write_bytes(canonical(manifest))


def rejected(package: Path, job: Path) -> bool:
    try: inspect_multistep_training_transaction(package, job, compile_preflight(job))
    except ContractValidationError: return True
    return False


def main() -> int:
    support = runpy.run_path(str(ROOT / "experiments/642_transactional_stage_orchestration_harness.py")); materialize = support["materialize"]
    checks: list[dict[str, object]] = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory); job, _ = materialize(base); request_path = job.parent / "authorization-request.json"; request = json.loads(request_path.read_text()); request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); request_path.write_bytes(canonical(request)); compiled = compile_preflight(job); output = job.parent / "training-output"; result = build_multistep_training_transaction(compiled, job, output); loop, journal = result["loop"], result["journal"]; steps = loop["step_records"]
        check("exact_optimizer_step_bound", loop["optimizer_steps_completed"] == 2 and len(steps) == 2)
        check("gradient_accumulation_honored", loop["gradient_accumulation_steps"] == 2 and loop["total_microbatches"] == 4 and all(step["accumulation_batches"] == 2 for step in steps))
        check("sampler_advance_is_exact", loop["final_sampler_state"]["draw_count"] == 4 and steps[-1]["sampler_draw_count_after"] == 4)
        train = set(result["sampler"]["plan"]["partitions"]["train"]); drawn = {item for step in steps for batch in step["drawn_causal_groups_by_accumulation"] for item in batch}
        check("only_whole_train_groups_drawn", drawn == train and all(len(batch) == 1 for step in steps for batch in step["drawn_causal_groups_by_accumulation"]))
        check("full_model_mutated", loop["initial_parameter_digest"] != loop["final_parameter_digest"])
        check("parameter_chain_is_contiguous", steps[0]["parameter_digest_after"] == steps[1]["parameter_digest_before"] and steps[-1]["parameter_digest_after"] == loop["final_parameter_digest"])
        check("scheduler_is_exact", [step["learning_rate"] for step in steps] == [learning_rate(1, 2), learning_rate(2, 2)])
        check("protected_halfspaces_hold", all(min(step["protected_projected_dots"].values()) >= -step["projection_tolerance"] for step in steps))
        check("gradients_and_clipping_are_finite", all(step["primary_gradient_l2"] > 0 and step["projected_gradient_l2"] > 0 and step["clip_reported_preclip_l2"] >= 0 for step in steps))
        state = safe_load((output / "training/model.safetensors").read_bytes())
        check("complete_nonexecutable_model_payload", len(state) > 0 and sum(value.numel() for value in state.values()) == 539698)
        check("probe_accounting_cannot_claim_external", loop["evidence_classification"] == "contract_probe" and loop["contract_probe_optimizer_steps"] == 2 and loop["external_candidate_optimizer_steps"] == loop["authentic_external_optimizer_steps"] == 0 and loop["authentic_external_training_accepted"] is False)
        check("third_transaction_event_committed", journal["completed_stages"] == ["authorize", "intake", "sample_and_train"] and journal["events"][2]["output_identity"] == loop["loop_id"])
        check("next_stage_is_validation", journal["status"] == "paused_after_training_gate3" and journal["next_stage"] == "validate_and_select" and journal["optimizer_steps"] == 2)
        replay = build_multistep_training_transaction(compiled, job, output)
        check("full_loop_replay_is_deterministic", replay["loop"]["loop_id"] == loop["loop_id"] and tree_hashes(output) == result["package"]["files"])
        relocated = base / "relocated"; relocated_job, _ = materialize(relocated); relocated_request = json.loads((relocated_job.parent / "authorization-request.json").read_text()); relocated_request["training"].update({"maximum_optimizer_steps": 2, "microbatch_size": 1, "gradient_accumulation_steps": 2}); (relocated_job.parent / "authorization-request.json").write_bytes(canonical(relocated_request)); relocated_compiled = compile_preflight(relocated_job); relocated_result = build_multistep_training_transaction(relocated_compiled, relocated_job, relocated_job.parent / "training-output")
        check("training_loop_relocation_passes", relocated_result["loop"]["loop_id"] == loop["loop_id"])
        attacks = []
        target = base / "claim"; shutil.copytree(output, target); claim = json.loads((target / "training/loop.json").read_text()); claim["authentic_external_optimizer_steps"] = 2; claim["authentic_external_training_accepted"] = True; (target / "training/loop.json").write_bytes(canonical(claim)); reseal(target); attacks.append(rejected(target, job))
        target = base / "scheduler"; shutil.copytree(output, target); changed = json.loads((target / "training/loop.json").read_text()); changed["step_records"][1]["learning_rate"] *= 2; step = changed["step_records"][1]; step["step_id"] = hashlib.sha256(canonical({key: value for key, value in step.items() if key != "step_id"})).hexdigest(); (target / "training/loop.json").write_bytes(canonical(changed)); reseal(target); attacks.append(rejected(target, job))
        target = base / "model"; shutil.copytree(output, target); payload = bytearray((target / "training/model.safetensors").read_bytes()); payload[-1] ^= 1; (target / "training/model.safetensors").write_bytes(payload); manifest = json.loads((target / "artifact_manifest.json").read_text()); manifest["files"] = tree_hashes(target); (target / "artifact_manifest.json").write_bytes(canonical(manifest)); attacks.append(rejected(target, job))
        check("claim_scheduler_and_model_tampering_rejected", all(attacks))
        if PACKAGE.exists(): shutil.rmtree(PACKAGE)
        shutil.copytree(output, PACKAGE)
    passed = sum(bool(item["passed"]) for item in checks); evidence = {"schema": "worldmodel.round642.bounded-multistep-optimizer-loop-evidence.v1", "round": 642, "gate": 3, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate2_evidence_identity": json.loads((ROOT / "data/round-642-transactional-stage-orchestration-evidence.json").read_text())["evidence_identity"], "journal_id": journal["journal_id"], "loop_id": loop["loop_id"], "optimizer_steps_completed": 2, "gradient_accumulation_steps": 2, "total_microbatches": 4, "contract_probe_optimizer_steps": 2, "external_candidate_optimizer_steps": 0, "authentic_external_optimizer_steps": 0, "authentic_external_training_accepted": False, "checkpoint_writes": 0, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
