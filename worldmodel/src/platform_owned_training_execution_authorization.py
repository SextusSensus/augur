"""Content-bound authorization boundary for the external no-code training runner."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

ROUND640_SEAL = "c5fe2f7109152e5a4e78ea026830fc78674138f448f82eadc7172a3a7b051e2d"
RUNNER_ID = "platform-owned-physical-recurrent-runner-v1"
PHRASE = "I authorize bounded external-data training under the declared limits."
FIELDS = {"schema", "request_id", "runner_id", "round640_seal_identity", "dataset", "training", "output_directory", "authorization", "authority"}
DATASET_FIELDS = {"path", "sha256", "bytes", "declared_external", "repository_fixture"}
TRAINING_FIELDS = {"maximum_optimizer_steps", "microbatch_size", "gradient_accumulation_steps", "job_seed", "compute_device"}
AUTHORIZATION_FIELDS = {"requested_by", "accepted_at_utc", "phrase", "permit_optimizer_steps", "permit_checkpoint_writes", "permit_blind_test"}
AUTHORITY = {"network_access_permitted": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("training authorization input is unreadable") from exc
    reject(not isinstance(value, dict), "training authorization root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def validate_request(raw: Mapping[str, Any]) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != FIELDS, "training authorization fields differ")
    reject(raw.get("schema") != "worldmodel.platform-owned-training-execution-request.v1", "training authorization schema differs")
    reject(raw.get("request_id") != "external-user-training-request-v1" or raw.get("runner_id") != RUNNER_ID, "training authorization identity differs")
    reject(raw.get("round640_seal_identity") != ROUND640_SEAL, "training authorization predecessor differs")
    dataset, training, authorization = raw.get("dataset"), raw.get("training"), raw.get("authorization")
    reject(not isinstance(dataset, Mapping) or set(dataset) != DATASET_FIELDS, "training authorization dataset fields differ")
    reject(not isinstance(training, Mapping) or set(training) != TRAINING_FIELDS, "training authorization limits differ")
    reject(not isinstance(authorization, Mapping) or set(authorization) != AUTHORIZATION_FIELDS, "training authorization consent fields differ")
    reject(raw.get("authority") != AUTHORITY, "training authorization physical authority differs")
    reject(not isinstance(raw.get("output_directory"), str) or not raw["output_directory"], "training authorization output differs")
    output = Path(raw["output_directory"])
    reject(output.is_absolute() or ".." in output.parts, "training authorization output traversal")
    steps, batch, accumulation = training.get("maximum_optimizer_steps"), training.get("microbatch_size"), training.get("gradient_accumulation_steps")
    reject(not isinstance(steps, int) or isinstance(steps, bool) or not 1 <= steps <= 100000, "training authorization step bound differs")
    reject(not isinstance(batch, int) or isinstance(batch, bool) or not 1 <= batch <= 4096, "training authorization microbatch differs")
    reject(not isinstance(accumulation, int) or isinstance(accumulation, bool) or not 1 <= accumulation <= 1024, "training authorization accumulation differs")
    reject(not isinstance(training.get("job_seed"), int) or isinstance(training.get("job_seed"), bool) or training["job_seed"] < 0, "training authorization seed differs")
    reject(training.get("compute_device") not in {"cpu", "cuda"}, "training authorization device differs")
    return dict(raw)


def compile_authorization(raw: Mapping[str, Any]) -> dict[str, Any]:
    request = validate_request(raw)
    dataset, consent = request["dataset"], request["authorization"]
    path = Path(dataset["path"]) if dataset["path"] else None
    dataset_present = path is not None and path.is_file()
    actual_sha = sha(path) if dataset_present else None
    actual_bytes = path.stat().st_size if dataset_present else None
    content_bound = dataset_present and dataset["sha256"] == actual_sha and dataset["bytes"] == actual_bytes
    external_declared = dataset["declared_external"] is True and dataset["repository_fixture"] is False
    consent_complete = (
        bool(consent["requested_by"])
        and _utc(consent["accepted_at_utc"])
        and consent["phrase"] == PHRASE
        and consent["permit_optimizer_steps"] is True
        and consent["permit_checkpoint_writes"] is True
        and consent["permit_blind_test"] is True
    )
    blockers = []
    if not dataset_present: blockers.append("external_dataset_missing")
    elif not content_bound: blockers.append("external_dataset_content_mismatch")
    if not external_declared: blockers.append("external_dataset_declaration_missing")
    if not consent_complete: blockers.append("explicit_training_authorization_missing")
    status = "authorized_for_bounded_external_execution" if not blockers else "blocked"
    identity_request = json.loads(canonical(request))
    identity_request["dataset"]["path"] = "content-addressed-external-dataset" if dataset_present else ""
    record = {
        "schema": "worldmodel.platform-owned-training-execution-authorization.v1",
        "request_sha256": hashlib.sha256(canonical(identity_request)).hexdigest(),
        "runner_id": RUNNER_ID,
        "round640_seal_identity": ROUND640_SEAL,
        "status": status,
        "blockers": blockers,
        "dataset_sha256": actual_sha,
        "dataset_bytes": actual_bytes,
        "maximum_optimizer_steps": request["training"]["maximum_optimizer_steps"],
        "microbatch_size": request["training"]["microbatch_size"],
        "gradient_accumulation_steps": request["training"]["gradient_accumulation_steps"],
        "job_seed": request["training"]["job_seed"],
        "compute_device": request["training"]["compute_device"],
        "optimizer_execution_authorized": status.startswith("authorized"),
        "checkpoint_writes_authorized": status.startswith("authorized"),
        "blind_test_authorized": status.startswith("authorized"),
        "user_code_files_required": 0,
        "user_callbacks_required": 0,
        "optimizer_steps": 0,
        "checkpoint_writes": 0,
        "actual_training_executed": False,
        "external_evaluation_performed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    record["authorization_id"] = hashlib.sha256(canonical(record)).hexdigest()
    return record


def build_authorization(source: Path, output: Path) -> dict[str, Any]:
    record = compile_authorization(load(source))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory)
        artifact = temp / "authorization.json"
        artifact.write_bytes(canonical(record))
        manifest = {"schema": "worldmodel.platform-owned-training-execution-authorization-package.v1", "authorization_id": record["authorization_id"], "files": {artifact.name: sha(artifact)}}
        (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_authorization(output, source)


def inspect_authorization(package: Path, source: Path) -> dict[str, Any]:
    manifest, record = load(package / "artifact_manifest.json"), load(package / "authorization.json")
    expected = compile_authorization(load(source))
    reject(manifest != {"schema": "worldmodel.platform-owned-training-execution-authorization-package.v1", "authorization_id": record.get("authorization_id"), "files": {"authorization.json": sha(package / "authorization.json")}}, "training authorization package differs")
    reject(record != expected, "training authorization record differs")
    return {"package": manifest, "authorization": record}


__all__ = ["AUTHORITY", "PHRASE", "ROUND640_SEAL", "RUNNER_ID", "build_authorization", "compile_authorization", "inspect_authorization", "validate_request"]
