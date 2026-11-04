from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .round677_external_target_declaration import canonical_id


SCHEMA = "worldmodel.round677.external-feasibility-response.v1"
HEX = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_TELEMETRY = {
    "sequence_number",
    "controller_timestamp",
    "joint_position",
    "joint_velocity",
    "end_effector_pose",
    "gripper_state",
    "issued_action",
    "safety_state",
}


class Round677FeasibilityResponseError(ValueError):
    pass


def _object(value: Any, name: str) -> dict:
    if not isinstance(value, dict):
        raise Round677FeasibilityResponseError(f"{name} must be an object")
    return value


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Round677FeasibilityResponseError(f"{name} must be a non-empty string")
    return value.strip()


def _positive(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) <= 0:
        raise Round677FeasibilityResponseError(f"{name} must be finite and positive")
    return float(value)


def _true(value: Any, name: str) -> bool:
    if value is not True:
        raise Round677FeasibilityResponseError(f"{name} must be true")
    return True


def _false(value: Any, name: str) -> bool:
    if value is not False:
        raise Round677FeasibilityResponseError(f"{name} must be false")
    return False


def validate(value: dict) -> dict:
    root = _object(value, "response")
    if root.get("schema") != SCHEMA or root.get("round") != 677:
        raise Round677FeasibilityResponseError("schema or round differs")
    source = _object(root.get("source_reply"), "source_reply")
    received = _text(source.get("received_at_utc"), "source_reply.received_at_utc")
    try:
        if datetime.fromisoformat(received.replace("Z", "+00:00")).tzinfo is None:
            raise ValueError
    except ValueError as exc:
        raise Round677FeasibilityResponseError("source_reply.received_at_utc must be timezone-aware ISO 8601") from exc
    digest = _text(source.get("sha256"), "source_reply.sha256")
    if not HEX.fullmatch(digest):
        raise Round677FeasibilityResponseError("source_reply.sha256 must be lowercase 64-hex")
    source_normalized = {
        "channel": _text(source.get("channel"), "source_reply.channel"),
        "received_at_utc": received,
        "sha256": digest,
        "repository_path": _text(source.get("repository_path"), "source_reply.repository_path"),
    }
    responder = _object(root.get("responder"), "responder")
    responder_normalized = {
        "organization": _text(responder.get("organization"), "responder.organization"),
        "facility": _text(responder.get("facility"), "responder.facility"),
        "name_or_role": _text(responder.get("name_or_role"), "responder.name_or_role"),
        "contact_identifier": _text(responder.get("contact_identifier"), "responder.contact_identifier"),
    }
    access = _object(root.get("access"), "access")
    access_normalized = {
        "external_research_access_available": _true(access.get("external_research_access_available"), "access.external_research_access_available"),
        "nondispatching_shadow_allowed": _true(access.get("nondispatching_shadow_allowed"), "access.nondispatching_shadow_allowed"),
        "structured_logs_exportable": _true(access.get("structured_logs_exportable"), "access.structured_logs_exportable"),
        "minimum_256_batches_feasible": _true(access.get("minimum_256_batches_feasible"), "access.minimum_256_batches_feasible"),
    }
    robot = _object(root.get("robot"), "robot")
    robot_normalized = {
        "manufacturer": _text(robot.get("manufacturer"), "robot.manufacturer"),
        "model": _text(robot.get("model"), "robot.model"),
        "stable_identity": _text(robot.get("stable_identity"), "robot.stable_identity"),
        "joint_count": robot.get("joint_count"),
        "controller": _text(robot.get("controller"), "robot.controller"),
        "firmware_or_revision": _text(robot.get("firmware_or_revision"), "robot.firmware_or_revision"),
        "middleware_version": _text(robot.get("middleware_version"), "robot.middleware_version"),
        "command_interface": _text(robot.get("command_interface"), "robot.command_interface"),
        "state_rate_hz": _positive(robot.get("state_rate_hz"), "robot.state_rate_hz"),
        "clock_domain": _text(robot.get("clock_domain"), "robot.clock_domain"),
    }
    if not isinstance(robot_normalized["joint_count"], int) or isinstance(robot_normalized["joint_count"], bool) or robot_normalized["joint_count"] != 7:
        raise Round677FeasibilityResponseError("robot.joint_count must equal the frozen seven-joint target")
    telemetry = root.get("telemetry_fields")
    if not isinstance(telemetry, list) or any(not isinstance(item, str) or not item for item in telemetry) or len(set(telemetry)) != len(telemetry):
        raise Round677FeasibilityResponseError("telemetry_fields must be a unique non-empty string list")
    missing = REQUIRED_TELEMETRY - set(telemetry)
    if missing:
        raise Round677FeasibilityResponseError(f"required telemetry fields are missing: {','.join(sorted(missing))}")
    perception = _object(root.get("perception"), "perception")
    perception_normalized = {
        "structured_object_state_available": _true(perception.get("structured_object_state_available"), "perception.structured_object_state_available"),
        "calibration_identity_available": _true(perception.get("calibration_identity_available"), "perception.calibration_identity_available"),
        "covariance_available": _true(perception.get("covariance_available"), "perception.covariance_available"),
        "occlusion_state_available": _true(perception.get("occlusion_state_available"), "perception.occlusion_state_available"),
        "raw_source_commitment_available": _true(perception.get("raw_source_commitment_available"), "perception.raw_source_commitment_available"),
    }
    roles = _object(root.get("independent_roles"), "independent_roles")
    roles_normalized = {
        "safety_owner_available": _true(roles.get("safety_owner_available"), "independent_roles.safety_owner_available"),
        "source_auditor_available": _true(roles.get("source_auditor_available"), "independent_roles.source_auditor_available"),
        "separate_outcome_custodian_available": _true(roles.get("separate_outcome_custodian_available"), "independent_roles.separate_outcome_custodian_available"),
        "roles_are_distinct": _true(roles.get("roles_are_distinct"), "independent_roles.roles_are_distinct"),
    }
    authority = _object(root.get("authority"), "authority")
    authority_normalized = {
        "reply_authenticity_verified": _false(authority.get("reply_authenticity_verified"), "authority.reply_authenticity_verified"),
        "external_evidence_accepted": _false(authority.get("external_evidence_accepted"), "authority.external_evidence_accepted"),
        "hardware_dispatch_authorized": _false(authority.get("hardware_dispatch_authorized"), "authority.hardware_dispatch_authorized"),
        "deployment_approved": _false(authority.get("deployment_approved"), "authority.deployment_approved"),
        "physical_execution_authorized": _false(authority.get("physical_execution_authorized"), "authority.physical_execution_authorized"),
    }
    normalized = {
        "schema": SCHEMA,
        "round": 677,
        "source_reply": source_normalized,
        "responder": responder_normalized,
        "access": access_normalized,
        "robot": robot_normalized,
        "telemetry_fields": sorted(telemetry),
        "perception": perception_normalized,
        "independent_roles": roles_normalized,
        "publication_conditions": _text(root.get("publication_conditions"), "publication_conditions"),
        "authority": authority_normalized,
    }
    normalized["feasibility_response_id"] = canonical_id(normalized)
    return normalized


def load_and_validate(path: str | Path) -> dict:
    source = Path(path)
    try:
        raw = source.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        raise Round677FeasibilityResponseError(f"cannot read feasibility response: {exc}") from exc
    normalized = validate(value)
    root = source.parent.resolve()
    relative = Path(normalized["source_reply"]["repository_path"])
    if relative.is_absolute():
        raise Round677FeasibilityResponseError("source_reply.repository_path must be relative")
    reply_path = (root / relative).resolve()
    try:
        reply_path.relative_to(root)
    except ValueError as exc:
        raise Round677FeasibilityResponseError("source_reply.repository_path escapes the response directory") from exc
    if reply_path == source.resolve():
        raise Round677FeasibilityResponseError("source reply must be distinct from the structured response")
    try:
        actual = hashlib.sha256(reply_path.read_bytes()).hexdigest()
    except OSError as exc:
        raise Round677FeasibilityResponseError("cannot read preserved source reply") from exc
    if actual != normalized["source_reply"]["sha256"]:
        raise Round677FeasibilityResponseError("preserved source reply SHA-256 differs")
    normalized["source_reply_bytes_verified"] = True
    return normalized


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
