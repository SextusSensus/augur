from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any


SCHEMA = "worldmodel.round677.external-target-declaration.v1"
ALLOWED_SOURCE_MODES = {"real_robot_shadow", "hardware_in_the_loop"}
ALLOWED_TASKS = {"push", "reach"}
ALLOWED_PERCEPTION_MODES = {"rgbd", "motion_capture", "fiducial", "calibrated_depth", "structured_external_tracking"}


class Round677TargetDeclarationError(ValueError):
    pass


def canonical_id(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def _object(value: Any, name: str) -> dict:
    if not isinstance(value, dict):
        raise Round677TargetDeclarationError(f"{name} must be an object")
    return value


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Round677TargetDeclarationError(f"{name} must be a non-empty string")
    return value.strip()


def _positive(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) <= 0:
        raise Round677TargetDeclarationError(f"{name} must be finite and positive")
    return float(value)


def _false(value: Any, name: str) -> bool:
    if value is not False:
        raise Round677TargetDeclarationError(f"{name} must be false at declaration")
    return False


def validate(value: dict) -> dict:
    root = _object(value, "declaration")
    if root.get("schema") != SCHEMA:
        raise Round677TargetDeclarationError("schema differs")
    if root.get("round") != 677:
        raise Round677TargetDeclarationError("round must equal 677")
    source_mode = _text(root.get("source_mode"), "source_mode")
    if source_mode not in ALLOWED_SOURCE_MODES:
        raise Round677TargetDeclarationError("source_mode is unsupported")

    source_owner = _object(root.get("source_owner"), "source_owner")
    source_owner_normalized = {
        "organization": _text(source_owner.get("organization"), "source_owner.organization"),
        "facility": _text(source_owner.get("facility"), "source_owner.facility"),
        "technical_contact_role": _text(source_owner.get("technical_contact_role"), "source_owner.technical_contact_role"),
    }

    robot = _object(root.get("robot"), "robot")
    robot_normalized = {
        "manufacturer": _text(robot.get("manufacturer"), "robot.manufacturer"),
        "model": _text(robot.get("model"), "robot.model"),
        "stable_identity": _text(robot.get("stable_identity"), "robot.stable_identity"),
        "joint_count": robot.get("joint_count"),
        "base_frame": _text(robot.get("base_frame"), "robot.base_frame"),
        "end_effector_frame": _text(robot.get("end_effector_frame"), "robot.end_effector_frame"),
    }
    if not isinstance(robot_normalized["joint_count"], int) or isinstance(robot_normalized["joint_count"], bool) or robot_normalized["joint_count"] <= 0:
        raise Round677TargetDeclarationError("robot.joint_count must be a positive integer")

    controller = _object(root.get("controller"), "controller")
    controller_normalized = {
        "name": _text(controller.get("name"), "controller.name"),
        "firmware_or_revision": _text(controller.get("firmware_or_revision"), "controller.firmware_or_revision"),
        "command_interface": _text(controller.get("command_interface"), "controller.command_interface"),
        "state_rate_hz": _positive(controller.get("state_rate_hz"), "controller.state_rate_hz"),
        "clock_domain": _text(controller.get("clock_domain"), "controller.clock_domain"),
    }

    middleware = _object(root.get("middleware"), "middleware")
    middleware_normalized = {
        "name": _text(middleware.get("name"), "middleware.name"),
        "version": _text(middleware.get("version"), "middleware.version"),
        "transport": _text(middleware.get("transport"), "middleware.transport"),
        "message_contract": _text(middleware.get("message_contract"), "middleware.message_contract"),
    }

    benchmark = _object(root.get("benchmark"), "benchmark")
    task = _text(benchmark.get("task"), "benchmark.task")
    if task not in ALLOWED_TASKS:
        raise Round677TargetDeclarationError("benchmark.task must be push or reach")
    benchmark_normalized = {
        "task": task,
        "workspace_frame": _text(benchmark.get("workspace_frame"), "benchmark.workspace_frame"),
        "object_identity": _text(benchmark.get("object_identity"), "benchmark.object_identity"),
        "goal_semantics": _text(benchmark.get("goal_semantics"), "benchmark.goal_semantics"),
        "success_semantics": _text(benchmark.get("success_semantics"), "benchmark.success_semantics"),
    }

    perception = _object(root.get("perception"), "perception")
    perception_mode = _text(perception.get("mode"), "perception.mode")
    if perception_mode not in ALLOWED_PERCEPTION_MODES:
        raise Round677TargetDeclarationError("perception.mode is unsupported")
    perception_normalized = {
        "mode": perception_mode,
        "provider": _text(perception.get("provider"), "perception.provider"),
        "device_or_system": _text(perception.get("device_or_system"), "perception.device_or_system"),
        "calibration_identity": _text(perception.get("calibration_identity"), "perception.calibration_identity"),
        "output_frame": _text(perception.get("output_frame"), "perception.output_frame"),
        "rate_hz": _positive(perception.get("rate_hz"), "perception.rate_hz"),
        "covariance_available": perception.get("covariance_available"),
        "occlusion_state_available": perception.get("occlusion_state_available"),
        "raw_source_commitment_available": perception.get("raw_source_commitment_available"),
    }
    for field in ("covariance_available", "occlusion_state_available", "raw_source_commitment_available"):
        if perception_normalized[field] is not True:
            raise Round677TargetDeclarationError(f"perception.{field} must be true")

    safety = _object(root.get("independent_safety"), "independent_safety")
    safety_normalized = {
        "organization": _text(safety.get("organization"), "independent_safety.organization"),
        "owner_name_or_role": _text(safety.get("owner_name_or_role"), "independent_safety.owner_name_or_role"),
        "independent_from_model_team": safety.get("independent_from_model_team"),
        "emergency_stop_owned": safety.get("emergency_stop_owned"),
        "protective_stop_owned": safety.get("protective_stop_owned"),
        "braking_test_authority": safety.get("braking_test_authority"),
        "approval_authority": _text(safety.get("approval_authority"), "independent_safety.approval_authority"),
    }
    for field in ("independent_from_model_team", "emergency_stop_owned", "protective_stop_owned", "braking_test_authority"):
        if safety_normalized[field] is not True:
            raise Round677TargetDeclarationError(f"independent_safety.{field} must be true")

    auditor = _object(root.get("external_auditor"), "external_auditor")
    custodian = _object(root.get("outcome_custodian"), "outcome_custodian")
    auditor_normalized = {
        "organization": _text(auditor.get("organization"), "external_auditor.organization"),
        "key_id": _text(auditor.get("key_id"), "external_auditor.key_id"),
        "registry_path": _text(auditor.get("registry_path"), "external_auditor.registry_path"),
    }
    custodian_normalized = {
        "organization": _text(custodian.get("organization"), "outcome_custodian.organization"),
        "key_id": _text(custodian.get("key_id"), "outcome_custodian.key_id"),
        "registry_path": _text(custodian.get("registry_path"), "outcome_custodian.registry_path"),
    }
    if auditor_normalized["organization"] == custodian_normalized["organization"] and auditor_normalized["key_id"] == custodian_normalized["key_id"]:
        raise Round677TargetDeclarationError("auditor and outcome custodian identities must differ")

    authority = _object(root.get("authority"), "authority")
    authority_normalized = {
        "dispatch_authorized": _false(authority.get("dispatch_authorized"), "authority.dispatch_authorized"),
        "deployment_approved": _false(authority.get("deployment_approved"), "authority.deployment_approved"),
        "physical_execution_authority": _false(authority.get("physical_execution_authority"), "authority.physical_execution_authority"),
    }
    normalized = {
        "schema": SCHEMA,
        "round": 677,
        "source_mode": source_mode,
        "source_owner": source_owner_normalized,
        "robot": robot_normalized,
        "controller": controller_normalized,
        "middleware": middleware_normalized,
        "benchmark": benchmark_normalized,
        "perception": perception_normalized,
        "independent_safety": safety_normalized,
        "external_auditor": auditor_normalized,
        "outcome_custodian": custodian_normalized,
        "authority": authority_normalized,
    }
    normalized["declaration_id"] = canonical_id(normalized)
    return normalized


def load_and_validate(path: str | Path) -> dict:
    source = Path(path)
    try:
        value = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Round677TargetDeclarationError(f"cannot read declaration: {exc}") from exc
    return validate(value)
