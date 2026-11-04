"""Atomic authorization/intake transaction for the single-command training runner."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
from .platform_owned_external_dataset_intake import build_intake, inspect_intake
from .platform_owned_training_execution_authorization import build_authorization, inspect_authorization


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("transactional orchestration input is unreadable") from exc
    reject(not isinstance(value, dict), "transactional orchestration root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root: Path) -> dict[str, str]:
    return {path.relative_to(root).as_posix(): sha(path) for path in sorted(root.rglob("*")) if path.is_file() and path.name != "artifact_manifest.json"}


def event(index: int, stage: str, input_identity: str, output_identity: str, previous_event_hash: str) -> dict[str, Any]:
    value = {"index": index, "stage": stage, "input_identity": input_identity, "output_identity": output_identity, "previous_event_hash": previous_event_hash, "status": "committed"}
    value["event_hash"] = hashlib.sha256(canonical(value)).hexdigest()
    return value


def build_authorization_intake_transaction(compiled: Mapping[str, Any], job_path: Path, output: Path) -> dict[str, Any]:
    preflight = compiled["preflight"]
    reject(preflight.get("status") != "ready_for_transactional_execution", "transaction lacks ready preflight")
    request = json.loads(json.dumps(compiled["request"]))
    dataset_path = Path(request["dataset"]["path"])
    reject(not dataset_path.is_absolute() or not dataset_path.is_file(), "transaction dataset path differs")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".transaction-") as directory:
        temp = Path(directory)
        (temp / "job.json").write_bytes(canonical(compiled["job"]))
        request_path = temp / "authorization-request-bound.json"
        request_path.write_bytes(canonical(request))
        authorization = build_authorization(request_path, temp / "authorization")["authorization"]
        intake = build_intake(dataset_path, temp / "authorization", request_path, temp / "intake")["intake"]
        first = event(0, "authorize", preflight["preflight_id"], authorization["authorization_id"], preflight["preflight_id"])
        second = event(1, "intake", authorization["authorization_id"], intake["intake_id"], first["event_hash"])
        journal = {"schema": "worldmodel.platform-owned-training-transaction-journal.v1", "job_id": compiled["job"]["job_id"], "preflight_id": preflight["preflight_id"], "events": [first, second], "completed_stages": ["authorize", "intake"], "next_stage": "sample_and_train", "status": "paused_after_intake_gate2", "optimizer_steps": 0, "checkpoint_writes": 0, "external_evaluation_performed": False, "actual_training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
        journal["journal_id"] = hashlib.sha256(canonical(journal)).hexdigest()
        (temp / "journal.json").write_bytes(canonical(journal))
        manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(temp)}
        (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            reject(not output.is_dir(), "transaction output target differs")
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_authorization_intake_transaction(output, job_path, compiled)


def inspect_authorization_intake_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any]) -> dict[str, Any]:
    manifest, journal = load(package / "artifact_manifest.json"), load(package / "journal.json")
    files = tree_hashes(package)
    reject(manifest != {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal.get("journal_id"), "files": files}, "transaction manifest differs")
    identity = {key: value for key, value in journal.items() if key != "journal_id"}
    reject(journal.get("journal_id") != hashlib.sha256(canonical(identity)).hexdigest(), "transaction journal identity differs")
    reject(journal.get("job_id") != compiled["job"]["job_id"] or journal.get("preflight_id") != compiled["preflight"]["preflight_id"], "transaction job lineage differs")
    reject(journal.get("completed_stages") != ["authorize", "intake"] or journal.get("next_stage") != "sample_and_train" or journal.get("status") != "paused_after_intake_gate2", "transaction lifecycle differs")
    events = journal.get("events")
    reject(not isinstance(events, list) or len(events) != 2, "transaction event count differs")
    expected_previous = compiled["preflight"]["preflight_id"]
    for index, (entry, stage) in enumerate(zip(events, ("authorize", "intake"))):
        reject(not isinstance(entry, dict) or entry.get("index") != index or entry.get("stage") != stage or entry.get("status") != "committed" or entry.get("previous_event_hash") != expected_previous, "transaction event order differs")
        event_identity = {key: value for key, value in entry.items() if key != "event_hash"}
        reject(entry.get("event_hash") != hashlib.sha256(canonical(event_identity)).hexdigest(), "transaction event hash differs")
        expected_previous = entry["event_hash"]
    request_path = package / "authorization-request-bound.json"
    request = load(request_path); dataset_path = Path(request["dataset"]["path"])
    authorization = inspect_authorization(package / "authorization", request_path)["authorization"]
    intake = inspect_intake(package / "intake", dataset_path, package / "authorization", request_path)["intake"]
    reject(events[0].get("input_identity") != compiled["preflight"]["preflight_id"] or events[0].get("output_identity") != authorization["authorization_id"], "transaction authorization receipt differs")
    reject(events[1].get("input_identity") != authorization["authorization_id"] or events[1].get("output_identity") != intake["intake_id"], "transaction intake receipt differs")
    reject(any(journal.get(key) not in (0, False) for key in ("optimizer_steps", "checkpoint_writes", "external_evaluation_performed", "actual_training_executed", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")), "transaction authority or execution differs")
    return {"package": manifest, "journal": journal, "authorization": authorization, "intake": intake, "preflight": compiled["preflight"]}


__all__ = ["build_authorization_intake_transaction", "event", "inspect_authorization_intake_transaction", "tree_hashes"]
