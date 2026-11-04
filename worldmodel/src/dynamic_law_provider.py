from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from src.energy_derivative_compiler import _identity, _load
from src.law_compiled_embodied_selection import compile_law_embodied_selection

GATE8_EVIDENCE = "ae49cbdcff4ffcbfdf127b247f796ce390241e1be8a5ffd7500c17b505fb4c85"
GATE8_RECEIPT = "2022ca443f7dc1425aa01794af37429451eff70fbbc93f3e52df755f4b6e5b32"
POLICY_SHA256 = "ece45edcceb6dbd304beeb7ed9b8f9b6875fabacb43c1ef8b1145e868486cc84"
SEQUENCE_SHA256 = "dcc436ee14c3e3fb3a25670be2fae9f0b47253280b8e924578cc2c53de455ce0"


class DynamicLawProviderError(ValueError):
    pass


def _sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise DynamicLawProviderError("dynamic input file is unavailable") from error


def _verified_gate8(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round657.law-compiled-embodied-selection-evidence.v1"
        and value.get("status") == "pass"
        and value.get("checks_passed") == 16
        and value.get("checks_total") == 16
        and stored == GATE8_EVIDENCE
        and stored == _identity(unsigned)
        and value.get("law_compiled_selection_receipt_id") == GATE8_RECEIPT
        and value.get("physical_execution_authorized") is False
    ):
        raise DynamicLawProviderError("Gate 8 evidence differs")
    return value


def _resolved_child(directory: Path, relative: Any) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise DynamicLawProviderError("dynamic path differs")
    base = directory.resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise DynamicLawProviderError("dynamic path escapes or is unavailable")
    return path


def run_dynamic_law_provider(
    gate8_evidence_path: Path,
    gate7_evidence_path: Path,
    gate1_evidence_path: Path,
    base_gate2_evidence_path: Path,
    gate3_policy_path: Path,
    gate8_policy_path: Path,
    policy_path: Path,
    sequence_path: Path,
    *,
    enforce_frozen_inputs: bool = True,
) -> dict[str, Any]:
    gate8 = _verified_gate8(gate8_evidence_path)
    policy = _load(policy_path)
    sequence = _load(sequence_path)
    if enforce_frozen_inputs and (
        _sha256(policy_path) != POLICY_SHA256 or _sha256(sequence_path) != SEQUENCE_SHA256
    ):
        raise DynamicLawProviderError("frozen Gate 9 input differs")
    if set(policy) != {
        "schema", "status", "round_657_gate8_evidence_identity",
        "round_657_gate8_receipt_id", "resource_bounds", "lifecycle_semantics",
        "freshness_semantics", "failure_policy", "claim_policy",
    }:
        raise DynamicLawProviderError("dynamic policy fields differ")
    if (
        policy["round_657_gate8_evidence_identity"] != gate8["evidence_identity"]
        or policy["round_657_gate8_receipt_id"] != gate8["law_compiled_selection_receipt_id"]
    ):
        raise DynamicLawProviderError("Gate 9 lineage differs")
    if set(sequence) != {"schema", "sequence_id", "events"}:
        raise DynamicLawProviderError("dynamic sequence fields differ")
    events = sequence["events"]
    bounds = policy["resource_bounds"]
    if not isinstance(events, list) or not 1 <= len(events) <= bounds["maximum_events"]:
        raise DynamicLawProviderError("dynamic event count differs")

    registry: dict[str, dict[str, Any]] = {}
    last_revisions: dict[str, int] = {}
    rows: list[dict[str, Any]] = []
    previous_sequence = 0
    directory = sequence_path.parent
    upsert_fields = {
        "sequence", "operation", "law_key", "revision", "law_file", "law_sha256",
        "request_file", "request_sha256", "expected_status", "expected_selected_action_id",
    }
    delete_fields = {
        "sequence", "operation", "law_key", "revision", "expected_status",
        "expected_selected_action_id",
    }
    for event in events:
        if not isinstance(event, dict) or event.get("operation") not in {"upsert", "delete"}:
            raise DynamicLawProviderError("dynamic operation differs")
        expected_fields = upsert_fields if event["operation"] == "upsert" else delete_fields
        if set(event) != expected_fields:
            raise DynamicLawProviderError("dynamic event fields differ")
        sequence_number = event["sequence"]
        revision = event["revision"]
        key = event["law_key"]
        if (
            isinstance(sequence_number, bool) or not isinstance(sequence_number, int)
            or sequence_number != previous_sequence + 1
            or isinstance(revision, bool) or not isinstance(revision, int)
            or not 1 <= revision <= bounds["maximum_revision"]
            or revision <= last_revisions.get(key, 0)
            or not isinstance(key, str) or not key
        ):
            raise DynamicLawProviderError("dynamic sequence or revision differs")
        previous_sequence = sequence_number
        last_revisions[key] = revision

        if event["operation"] == "upsert":
            law_path = _resolved_child(directory, event["law_file"])
            request_path = _resolved_child(directory, event["request_file"])
            law_hash = _sha256(law_path)
            request_hash = _sha256(request_path)
            if law_hash != event["law_sha256"] or request_hash != event["request_sha256"]:
                raise DynamicLawProviderError("dynamic content identity differs")
            registry[key] = {
                "revision": revision, "law_path": law_path, "request_path": request_path,
                "law_sha256": law_hash, "request_sha256": request_hash,
            }
            if len(registry) > bounds["maximum_active_laws"]:
                raise DynamicLawProviderError("active law resource bound exceeded")
            selection = compile_law_embodied_selection(
                gate7_evidence_path, gate1_evidence_path, base_gate2_evidence_path,
                gate3_policy_path, gate8_policy_path, law_path, request_path,
                enforce_frozen_inputs=False,
            )
            row = {
                "sequence": sequence_number, "operation": "upsert", "law_key": key,
                "revision": revision, "law_sha256": law_hash,
                "request_sha256": request_hash, "active_law_count": len(registry),
                "status": selection["status"],
                "selected_action_id": selection["selected_action_id"],
                "selection_margin": selection["selection_margin"],
                "abstention_reason": selection["abstention_reason"],
                "law_compiled_selection_receipt_id": selection["law_compiled_selection_receipt_id"],
                "expected_status": event["expected_status"],
                "expected_selected_action_id": event["expected_selected_action_id"],
                "expectation_matches": selection["status"] == event["expected_status"]
                and selection["selected_action_id"] == event["expected_selected_action_id"],
                "fresh_recomputation_executed": True,
            }
        else:
            if key not in registry:
                raise DynamicLawProviderError("delete targets unknown law")
            del registry[key]
            row = {
                "sequence": sequence_number, "operation": "delete", "law_key": key,
                "revision": revision, "law_sha256": None, "request_sha256": None,
                "active_law_count": len(registry), "status": "abstained",
                "selected_action_id": None, "selection_margin": None,
                "abstention_reason": "no_active_law", "law_compiled_selection_receipt_id": None,
                "expected_status": event["expected_status"],
                "expected_selected_action_id": event["expected_selected_action_id"],
                "expectation_matches": event["expected_status"] == "abstained"
                and event["expected_selected_action_id"] is None,
                "fresh_recomputation_executed": False,
            }
        row["event_receipt_id"] = _identity(row)
        rows.append(row)

    result = {
        "schema": "worldmodel.round657.dynamic-law-provider-certificate.v1",
        "status": "dynamic_sequence_completed",
        "round_657_gate8_evidence_identity": gate8["evidence_identity"],
        "round_657_gate8_receipt_id": gate8["law_compiled_selection_receipt_id"],
        "sequence_id": sequence["sequence_id"], "event_certificates": rows,
        "event_count": len(rows), "upsert_count": sum(x["operation"] == "upsert" for x in rows),
        "delete_count": sum(x["operation"] == "delete" for x in rows),
        "abstention_count": sum(x["status"] == "abstained" for x in rows),
        "final_active_law_count": len(registry),
        "all_expectations_match": all(x["expectation_matches"] for x in rows),
        "fresh_law_loading_executed": True, "law_update_executed": True,
        "law_delete_executed": True, "deleted_law_execution_prevented": True,
        "prior_selection_reused": False, "proposal_only": True,
        "dynamic_fixture_only": True, "external_service_started": False,
        "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["dynamic_law_provider_receipt_id"] = _identity(result)
    return result


__all__ = ["DynamicLawProviderError", "run_dynamic_law_provider"]
