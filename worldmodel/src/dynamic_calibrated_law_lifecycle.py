from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.typed_calibrated_law_revision import emit_typed_calibrated_law_revision
from src.variable_scene_reasoning_contract import canonical

GATE8_EVIDENCE = "76366b031dbf5e7e41f9a69beee0806f6b6c07736ce01aaae70873820860a0fe"
GATE8_RECEIPT = "3935e4d89ef59bf0243c5a99c5ab778d7c86e2a3866466b2569bfbe35a85f78f"
POLICY_SHA256 = "cd24fedc04b59fb40f07fd8699eedc0788e23e1b36a69fb2c299c361458ba145"
SEQUENCE_SHA256 = "e8d7c53d6280cc221b68da4a0263ee22a412552e68c508579e26a9e8facfa93f"


class DynamicCalibratedLawLifecycleError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise DynamicCalibratedLawLifecycleError("dynamic JSON input differs") from error
    if not isinstance(value, dict):
        raise DynamicCalibratedLawLifecycleError("dynamic JSON root differs")
    return value


def _sha(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise DynamicCalibratedLawLifecycleError("dynamic input unavailable") from error


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _verified_gate8(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round658.typed-calibrated-law-revision-evidence.v1"
        and value.get("round") == 658 and value.get("gate") == 8
        and value.get("status") == "pass" and value.get("checks_passed") == 16
        and stored == GATE8_EVIDENCE == _identity(unsigned)
        and value.get("typed_calibrated_law_revision_receipt_id") == GATE8_RECEIPT
        and value.get("physical_execution_authorized") is False
    ):
        raise DynamicCalibratedLawLifecycleError("Gate 8 evidence differs")
    return value


def _child(directory: Path, relative: Any, maximum_bytes: int) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise DynamicCalibratedLawLifecycleError("dynamic request path differs")
    base = directory.resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or not path.is_file() or path.stat().st_size > maximum_bytes:
        raise DynamicCalibratedLawLifecycleError("dynamic request escapes, is unavailable, or is oversized")
    return path


def run_dynamic_calibrated_law_lifecycle(
    gate8_evidence_path: Path, gate7_evidence_path: Path, heldout_certificate_path: Path,
    smooth_certificate_path: Path, contact_certificate_path: Path, gate8_policy_path: Path,
    policy_path: Path, sequence_path: Path, round657_gate1_evidence_path: Path,
    round657_gate2_evidence_path: Path, round657_gate2_policy_path: Path,
    round657_gate3_policy_path: Path, law_set_path: Path, base_bindings_path: Path,
    *, enforce_frozen_inputs: bool = True,
) -> dict[str, Any]:
    gate8 = _verified_gate8(gate8_evidence_path)
    if enforce_frozen_inputs and (_sha(policy_path) != POLICY_SHA256 or _sha(sequence_path) != SEQUENCE_SHA256):
        raise DynamicCalibratedLawLifecycleError("frozen Gate 9 input differs")
    policy, sequence = _load(policy_path), _load(sequence_path)
    if policy.get("schema") != "worldmodel.round658.dynamic-calibrated-law-lifecycle-policy.v1" or policy.get("status") != "frozen-before-execution" or policy.get("round_658_gate8_evidence_identity") != gate8["evidence_identity"] or policy.get("round_658_gate8_receipt_id") != gate8["typed_calibrated_law_revision_receipt_id"]:
        raise DynamicCalibratedLawLifecycleError("dynamic policy lineage differs")
    if set(sequence) != {"schema", "sequence_id", "events"} or sequence.get("schema") != "worldmodel.round658.dynamic-calibrated-law-sequence.v1":
        raise DynamicCalibratedLawLifecycleError("dynamic sequence differs")
    bounds = policy.get("resource_bounds", {})
    events = sequence.get("events")
    if not isinstance(events, list) or not 1 <= len(events) <= bounds.get("maximum_events", 0):
        raise DynamicCalibratedLawLifecycleError("dynamic event count differs")
    active: dict[str, dict[str, Any]] = {}
    revisions: dict[str, int] = {}
    rows: list[dict[str, Any]] = []
    previous_sequence = 0
    for event in events:
        if not isinstance(event, dict) or event.get("operation") not in {"upsert", "delete"}:
            raise DynamicCalibratedLawLifecycleError("dynamic operation differs")
        upsert = event["operation"] == "upsert"
        required = {"sequence", "operation", "law_key", "revision", "request_file", "request_sha256", "expected_request_id"} if upsert else {"sequence", "operation", "law_key", "revision", "expected_status"}
        if set(event) != required:
            raise DynamicCalibratedLawLifecycleError("dynamic event fields differ")
        number, revision, key = event["sequence"], event["revision"], event["law_key"]
        if isinstance(number, bool) or not isinstance(number, int) or number != previous_sequence + 1 or isinstance(revision, bool) or not isinstance(revision, int) or not 1 <= revision <= bounds["maximum_revision"] or revision <= revisions.get(key, 0) or not isinstance(key, str) or not key:
            raise DynamicCalibratedLawLifecycleError("stale sequence or revision")
        previous_sequence, revisions[key] = number, revision
        if upsert:
            request_path = _child(sequence_path.parent, event["request_file"], bounds["maximum_request_bytes"])
            request_hash = _sha(request_path)
            if request_hash != event["request_sha256"]:
                raise DynamicCalibratedLawLifecycleError("dynamic request content differs")
            certificate = emit_typed_calibrated_law_revision(
                gate7_evidence_path, heldout_certificate_path, smooth_certificate_path,
                contact_certificate_path, gate8_policy_path, request_path,
                round657_gate1_evidence_path, round657_gate2_evidence_path,
                round657_gate2_policy_path, round657_gate3_policy_path, law_set_path,
                base_bindings_path,
            )
            emitted = certificate["emitted_revision"]
            if emitted["revision_id"] != event["expected_request_id"]:
                raise DynamicCalibratedLawLifecycleError("fresh request expectation differs")
            active[key] = {"revision": revision, "receipt": certificate["typed_calibrated_law_revision_receipt_id"]}
            if len(active) > bounds["maximum_active_revisions"]:
                raise DynamicCalibratedLawLifecycleError("active revision resource bound exceeded")
            row = {"sequence": number, "operation": "upsert", "law_key": key, "revision": revision, "request_sha256": request_hash, "request_id": emitted["revision_id"], "calibrated_law_revision_id": emitted["calibrated_law_revision_id"], "typed_calibrated_law_revision_receipt_id": certificate["typed_calibrated_law_revision_receipt_id"], "aggregate_consequence_width_ratio": certificate["aggregate_consequence_width_ratio"], "active_revision_count": len(active), "status": "validated_typed_law_revision_emitted", "fresh_recomputation_executed": True, "expectation_matches": True}
        else:
            if key not in active:
                raise DynamicCalibratedLawLifecycleError("delete targets unknown revision")
            del active[key]
            row = {"sequence": number, "operation": "delete", "law_key": key, "revision": revision, "request_sha256": None, "request_id": None, "calibrated_law_revision_id": None, "typed_calibrated_law_revision_receipt_id": None, "aggregate_consequence_width_ratio": None, "active_revision_count": len(active), "status": "abstained", "abstention_reason": "no_active_calibrated_law", "fresh_recomputation_executed": False, "expectation_matches": event["expected_status"] == "abstained"}
        row["event_receipt_id"] = _identity(row)
        rows.append(row)
    result = {"schema": "worldmodel.round658.dynamic-calibrated-law-lifecycle-certificate.v1", "status": "dynamic_lifecycle_completed", "round_658_gate8_evidence_identity": gate8["evidence_identity"], "round_658_gate8_receipt_id": gate8["typed_calibrated_law_revision_receipt_id"], "sequence_id": sequence["sequence_id"], "event_certificates": rows, "event_count": len(rows), "upsert_count": sum(row["operation"] == "upsert" for row in rows), "delete_count": sum(row["operation"] == "delete" for row in rows), "final_active_revision_count": len(active), "all_expectations_match": all(row["expectation_matches"] for row in rows), "fresh_recomputation_executed": True, "revision_update_executed": True, "revision_delete_executed": True, "deleted_revision_reuse_prevented": True, "prior_revision_reused": False, "proposal_only": True, "dynamic_fixture_only": True, "external_calibration_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["dynamic_calibrated_law_lifecycle_receipt_id"] = _identity(result)
    return result


__all__ = ["DynamicCalibratedLawLifecycleError", "run_dynamic_calibrated_law_lifecycle"]
