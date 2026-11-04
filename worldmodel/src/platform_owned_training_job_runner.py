"""Single-command, fail-closed training-job preflight and orchestration boundary."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
from .platform_owned_training_execution_authorization import RUNNER_ID, compile_authorization

ROUND641_SEAL = "a32c3010ede3c46d08778b0178e5cda59bed6c29cfe4e9126d33da2b1dd85396"
SCHEMA = "worldmodel.platform-owned-training-job.v2"
FIELDS = {"schema", "job_id", "runner_id", "round641_seal_identity", "authorization_request", "output_directory", "evidence_classification", "stages", "resume", "authority"}
STAGES = ["authorize", "intake", "sample_and_train", "validate_and_select", "calibrate", "blind_test", "export", "finalize"]
RESUME = {"policy": "exact-or-start", "checkpoint_interval_steps": 1, "validation_interval_steps": 1}
AUTHORITY = {"network_access_permitted": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("training job input is unreadable") from exc
    reject(not isinstance(value, dict), "training job root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_relative(value: Any, field: str) -> Path:
    reject(not isinstance(value, str) or not value, field + " differs")
    path = Path(value)
    reject(path.is_absolute() or ".." in path.parts or path == Path("."), field + " traversal")
    return path


def validate_job(raw: Mapping[str, Any]) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != FIELDS, "training job fields differ")
    reject(raw.get("schema") != SCHEMA or raw.get("job_id") != "external-physical-recurrent-training-v2", "training job identity differs")
    reject(raw.get("runner_id") != RUNNER_ID or raw.get("round641_seal_identity") != ROUND641_SEAL, "training job runner lineage differs")
    safe_relative(raw.get("authorization_request"), "training job authorization path")
    safe_relative(raw.get("output_directory"), "training job output path")
    reject(raw.get("evidence_classification") not in {"contract_probe", "external_candidate"}, "training job evidence classification differs")
    reject(raw.get("stages") != STAGES or raw.get("resume") != RESUME, "training job lifecycle differs")
    reject(raw.get("authority") != AUTHORITY, "training job authority differs")
    return dict(raw)


def compile_preflight(job_path: Path) -> dict[str, Any]:
    job = validate_job(load(job_path))
    request_path = (job_path.resolve().parent / safe_relative(job["authorization_request"], "training job authorization path")).resolve()
    request = load(request_path)
    dataset = request.get("dataset")
    if isinstance(dataset, dict) and isinstance(dataset.get("path"), str) and dataset["path"]:
        candidate = Path(dataset["path"])
        if not candidate.is_absolute():
            request = json.loads(json.dumps(request))
            request["dataset"]["path"] = str((request_path.parent / candidate).resolve())
    authorization = compile_authorization(request)
    blockers = list(authorization["blockers"])
    status = "ready_for_transactional_execution" if not blockers else "blocked"
    record = {
        "schema": "worldmodel.platform-owned-training-job-preflight.v1",
        "job_id": job["job_id"],
        "runner_id": job["runner_id"],
        "round641_seal_identity": job["round641_seal_identity"],
        "job_sha256": hashlib.sha256(canonical(job)).hexdigest(),
        "authorization_id": authorization["authorization_id"],
        "authorization_status": authorization["status"],
        "evidence_classification": job["evidence_classification"],
        "status": status,
        "blockers": blockers,
        "required_action": None if not blockers else "attach exact external dataset bytes and complete explicit authorization",
        "resolved_stages": [{"index": index, "name": name, "status": "pending"} for index, name in enumerate(STAGES)],
        "phase": "gate1_preflight_only",
        "optimizer_steps": 0,
        "checkpoint_writes": 0,
        "external_evaluation_performed": False,
        "actual_training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    record["preflight_id"] = hashlib.sha256(canonical(record)).hexdigest()
    return {"job": job, "request": request, "authorization": authorization, "preflight": record}


def run_job(job_path: Path, resume_checkpoint: Path | None = None) -> dict[str, Any]:
    compiled = compile_preflight(job_path)
    output = (job_path.resolve().parent / safe_relative(compiled["job"]["output_directory"], "training job output path")).resolve()
    if compiled["preflight"]["status"] == "ready_for_transactional_execution":
        from .platform_owned_multistep_training_loop import build_multistep_training_transaction
        return build_multistep_training_transaction(compiled, job_path, output, write_periodic_checkpoints=True, resume_checkpoint=resume_checkpoint, scheduled_validation=True, postfreeze_evaluation=True, signed_export=True, fault_recovery_audit=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory)
        (temp / "job.json").write_bytes(canonical(compiled["job"]))
        (temp / "authorization.json").write_bytes(canonical(compiled["authorization"]))
        (temp / "preflight.json").write_bytes(canonical(compiled["preflight"]))
        files = {path.name: sha(path) for path in temp.iterdir()}
        manifest = {"schema": "worldmodel.platform-owned-training-job-preflight-package.v1", "preflight_id": compiled["preflight"]["preflight_id"], "files": files}
        (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            reject(not output.is_dir(), "training job output target differs")
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_job_output(output, job_path)


def inspect_job_output(package: Path, job_path: Path) -> dict[str, Any]:
    manifest = load(package / "artifact_manifest.json")
    if manifest.get("schema") == "worldmodel.platform-owned-training-transaction-package.v1":
        compiled = compile_preflight(job_path)
        if (package / "training/loop.json").is_file():
            if (package / "audit/fault-recovery-audit.json").is_file():
                from .platform_owned_fault_recovery_audit import inspect_fault_recovery_transaction
                return inspect_fault_recovery_transaction(package, job_path, compiled)
            if (package / "export/export.json").is_file():
                from .platform_owned_orchestrated_signed_export import inspect_signed_export_transaction
                return inspect_signed_export_transaction(package, job_path, compiled)
            if (package / "evaluation/frozen-blind-evaluation.json").is_file():
                from .platform_owned_frozen_blind_evaluation import inspect_frozen_blind_evaluation_transaction
                return inspect_frozen_blind_evaluation_transaction(package, job_path, compiled)
            if (package / "validation/selection.json").is_file():
                from .platform_owned_scheduled_validation import inspect_scheduled_validation_transaction
                return inspect_scheduled_validation_transaction(package, job_path, compiled)
            from .platform_owned_multistep_training_loop import inspect_multistep_training_transaction
            return inspect_multistep_training_transaction(package, job_path, compiled)
        from .platform_owned_transactional_orchestrator import inspect_authorization_intake_transaction
        return inspect_authorization_intake_transaction(package, job_path, compiled)
    job, authorization, preflight = (load(package / name) for name in ("job.json", "authorization.json", "preflight.json"))
    files = {path.name: sha(path) for path in package.iterdir() if path.name != "artifact_manifest.json"}
    reject(set(files) != {"job.json", "authorization.json", "preflight.json"}, "training job output files differ")
    reject(manifest != {"schema": "worldmodel.platform-owned-training-job-preflight-package.v1", "preflight_id": preflight.get("preflight_id"), "files": files}, "training job output manifest differs")
    expected = compile_preflight(job_path)
    reject(job != expected["job"] or authorization != expected["authorization"] or preflight != expected["preflight"], "training job output content differs")
    identity = {key: value for key, value in preflight.items() if key != "preflight_id"}
    reject(preflight.get("preflight_id") != hashlib.sha256(canonical(identity)).hexdigest(), "training job preflight identity differs")
    return {"package": manifest, "job": job, "authorization": authorization, "preflight": preflight}


__all__ = ["AUTHORITY", "FIELDS", "RESUME", "ROUND641_SEAL", "SCHEMA", "STAGES", "compile_preflight", "inspect_job_output", "run_job", "validate_job"]
