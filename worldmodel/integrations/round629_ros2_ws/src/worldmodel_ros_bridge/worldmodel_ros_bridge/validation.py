"""Exact, fail-closed semantic validation for generated Round 629 messages."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_TOKEN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,127}$")
_DECISIONS = frozenset(("command", "hold", "fault"))
_SEVERITIES = frozenset(("warning", "protective", "emergency"))


class SemanticRefusal(ValueError):
    """A message is structurally transportable but violates the frozen contract."""

    def __init__(self, fault_class: str):
        super().__init__(fault_class)
        self.fault_class = fault_class


@dataclass(frozen=True)
class ExpectedContract:
    protocol_identity: str
    manifest_identity: str
    selection_identity: str
    session_id: str
    embodiment_id: str
    vendor_id: str
    epoch: int
    channels_by_family: Mapping[str, tuple[str, ...]]
    dimensions_by_family: Mapping[str, tuple[str, ...]]
    bounds_by_family: Mapping[str, tuple[tuple[float, float], ...]]
    maximum_lifetime_ns: int


def _token(value: str, name: str) -> None:
    if not isinstance(value, str) or _TOKEN.fullmatch(value) is None:
        raise SemanticRefusal(f"invalid_{name}")


def _hash(value: str, name: str) -> None:
    if _SHA256.fullmatch(value) is None:
        raise SemanticRefusal(f"invalid_{name}")


def validate_identity(identity, expected: ExpectedContract, now_ns: int) -> None:
    for name in (
        "protocol_identity", "manifest_identity", "selection_identity", "session_id",
        "source_id", "embodiment_id", "vendor_id",
    ):
        _token(getattr(identity, name), name)
    exact = {
        "protocol_identity": expected.protocol_identity,
        "manifest_identity": expected.manifest_identity,
        "selection_identity": expected.selection_identity,
        "session_id": expected.session_id,
        "embodiment_id": expected.embodiment_id,
        "vendor_id": expected.vendor_id,
        "epoch": expected.epoch,
    }
    for name, wanted in exact.items():
        if getattr(identity, name) != wanted:
            raise SemanticRefusal(f"mismatched_{name}")
    if identity.physical_execution_authorized:
        raise SemanticRefusal("physical_authority_forbidden")
    if identity.cycle < 1 or identity.sequence < 1:
        raise SemanticRefusal("nonpositive_lifecycle_counter")
    if identity.monotonic_time_ns < 0 or identity.valid_until_ns <= identity.monotonic_time_ns:
        raise SemanticRefusal("invalid_validity_interval")
    if identity.valid_until_ns - identity.monotonic_time_ns > expected.maximum_lifetime_ns:
        raise SemanticRefusal("excessive_lifetime")
    if now_ns < identity.monotonic_time_ns:
        raise SemanticRefusal("future_message")
    if now_ns > identity.valid_until_ns:
        raise SemanticRefusal("expired_message")


def validate_contract_announcement(message, expected: ExpectedContract) -> None:
    exact = {
        "protocol_identity": expected.protocol_identity,
        "manifest_identity": expected.manifest_identity,
        "selection_identity": expected.selection_identity,
        "embodiment_id": expected.embodiment_id,
        "vendor_id": expected.vendor_id,
    }
    for name, wanted in exact.items():
        _token(getattr(message, name), name)
        if getattr(message, name) != wanted:
            raise SemanticRefusal(f"mismatched_{name}")
    _token(message.family, "family")
    if message.family not in expected.channels_by_family:
        raise SemanticRefusal("unsupported_family")
    channels = tuple(message.channels)
    dimensions = tuple(message.dimensions)
    lower = tuple(message.lower_bounds)
    upper = tuple(message.upper_bounds)
    if channels != expected.channels_by_family[message.family]:
        raise SemanticRefusal("channel_contract_mismatch")
    if dimensions != expected.dimensions_by_family[message.family]:
        raise SemanticRefusal("dimension_contract_mismatch")
    bounds = expected.bounds_by_family[message.family]
    if lower != tuple(value[0] for value in bounds) or upper != tuple(value[1] for value in bounds):
        raise SemanticRefusal("bound_contract_mismatch")
    if message.maximum_lifetime_ns != expected.maximum_lifetime_ns:
        raise SemanticRefusal("lifetime_contract_mismatch")
    if not message.reliable_required or not message.transient_local_required:
        raise SemanticRefusal("qos_contract_mismatch")
    if message.physical_execution_authorized:
        raise SemanticRefusal("physical_authority_forbidden")


def validate_vector(vector, expected: ExpectedContract, *, allow_empty: bool = False) -> None:
    _token(vector.family, "family")
    if vector.family not in expected.channels_by_family:
        raise SemanticRefusal("unsupported_family")
    channels = tuple(vector.channels)
    dimensions = tuple(vector.dimensions)
    values = tuple(vector.values)
    if allow_empty and not channels and not dimensions and not values:
        return
    if channels != expected.channels_by_family[vector.family]:
        raise SemanticRefusal("channel_contract_mismatch")
    if dimensions != expected.dimensions_by_family[vector.family]:
        raise SemanticRefusal("dimension_contract_mismatch")
    if len(values) != len(channels):
        raise SemanticRefusal("value_dimension_mismatch")
    if not all(math.isfinite(value) for value in values):
        raise SemanticRefusal("nonfinite_value")
    bounds = expected.bounds_by_family[vector.family]
    if len(bounds) != len(values):
        raise SemanticRefusal("bound_dimension_mismatch")
    if any(value < lower or value > upper for value, (lower, upper) in zip(values, bounds)):
        raise SemanticRefusal("value_out_of_bounds")


def validate_state(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    _token(message.frame_id, "frame_id")
    validate_vector(message.state, expected)
    _hash(message.receipt_sha256, "state_receipt_sha256")


def validate_proposal(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    validate_vector(message.action, expected)
    _hash(message.state_receipt_sha256, "state_receipt_sha256")
    _hash(message.proposal_sha256, "proposal_sha256")


def validate_decision(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    if message.decision not in _DECISIONS:
        raise SemanticRefusal("invalid_decision")
    _hash(message.proposal_sha256, "proposal_sha256")
    _hash(message.decision_sha256, "decision_sha256")
    if message.decision == "command":
        validate_vector(message.command, expected)
        if message.reason:
            raise SemanticRefusal("command_reason_not_empty")
    else:
        validate_vector(message.command, expected, allow_empty=True)
        if message.command.channels or message.command.dimensions or message.command.values:
            raise SemanticRefusal("nondispatch_decision_has_command")
        _token(message.reason, "reason")


def validate_acknowledgement(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    _hash(message.decision_sha256, "decision_sha256")
    _hash(message.device_receipt_sha256, "device_receipt_sha256")
    if message.accepted and message.reason:
        raise SemanticRefusal("accepted_ack_has_reason")
    if not message.accepted:
        _token(message.reason, "reason")


def validate_outcome(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    _hash(message.device_receipt_sha256, "device_receipt_sha256")
    _hash(message.outcome_sha256, "outcome_sha256")
    validate_vector(message.observed_state, expected)
    if message.completed and message.reason:
        raise SemanticRefusal("completed_outcome_has_reason")
    if not message.completed:
        _token(message.reason, "reason")


def validate_heartbeat(message, protocol_identity: str, session_id: str, now_ns: int,
                       maximum_lifetime_ns: int) -> None:
    for name in ("protocol_identity", "session_id", "source_id"):
        _token(getattr(message, name), name)
    if message.protocol_identity != protocol_identity or message.session_id != session_id:
        raise SemanticRefusal("heartbeat_identity_mismatch")
    if message.physical_execution_authorized:
        raise SemanticRefusal("physical_authority_forbidden")
    if message.epoch < 1 or message.sequence < 1:
        raise SemanticRefusal("nonpositive_lifecycle_counter")
    if message.valid_until_ns <= message.monotonic_time_ns:
        raise SemanticRefusal("invalid_validity_interval")
    if message.valid_until_ns - message.monotonic_time_ns > maximum_lifetime_ns:
        raise SemanticRefusal("excessive_lifetime")
    if now_ns < message.monotonic_time_ns or now_ns > message.valid_until_ns:
        raise SemanticRefusal("heartbeat_not_fresh")


def validate_fault_audit(message, expected: ExpectedContract, now_ns: int) -> None:
    validate_identity(message.identity, expected, now_ns)
    if message.severity not in _SEVERITIES:
        raise SemanticRefusal("invalid_fault_severity")
    _token(message.fault_class, "fault_class")
    if message.semantic_decision not in ("hold", "fault"):
        raise SemanticRefusal("invalid_fault_decision")
    _hash(message.related_receipt_sha256, "related_receipt_sha256")
    _hash(message.previous_audit_sha256, "previous_audit_sha256")
    _hash(message.audit_sha256, "audit_sha256")
    if not message.latched:
        raise SemanticRefusal("fault_not_latched")
    if message.dispatch_permitted:
        raise SemanticRefusal("fault_dispatch_permitted")
    if message.physical_execution_authorized:
        raise SemanticRefusal("physical_authority_forbidden")


def validate_unique(values: Iterable[str], name: str) -> None:
    materialized: Sequence[str] = tuple(values)
    if len(materialized) != len(set(materialized)):
        raise SemanticRefusal(f"duplicate_{name}")
