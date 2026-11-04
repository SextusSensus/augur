"""Deterministic defense-in-depth supervisor for structured robot commands.

This research component is not a safety-rated controller or certification.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping, Sequence

from .contracts import ContractValidationError


class SafetyState(str, Enum):
    READY = "ready"
    PROTECTIVE_STOP = "protective_stop_latched"
    EMERGENCY_STOP = "emergency_stop_latched"


@dataclass(frozen=True, slots=True)
class SafetyEnvelope:
    schema_version: str
    envelope_id: str
    embodiment_id: str
    joint_names: tuple[str, ...]
    joint_position_min_rad: tuple[float, ...]
    joint_position_max_rad: tuple[float, ...]
    joint_position_margin_rad: tuple[float, ...]
    joint_velocity_limit_rad_s: tuple[float, ...]
    joint_torque_limit_nm: tuple[float, ...]
    joint_braking_deceleration_rad_s2: tuple[float, ...]
    maximum_end_effector_speed_m_s: float
    maximum_external_force_n: float
    control_period_s: float
    reaction_time_s: float
    maximum_observation_age_s: float
    human_margin_m: float
    human_braking_deceleration_m_s2: float
    obstacle_margin_m: float
    obstacle_braking_deceleration_m_s2: float

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "SafetyEnvelope":
        if not isinstance(payload, Mapping):
            raise ContractValidationError("safety envelope must be an object")
        expected = set(cls.__dataclass_fields__)
        if set(payload) != expected:
            raise ContractValidationError(f"safety envelope fields must be exactly {sorted(expected)}")
        values = dict(payload)
        for name in (
            "joint_names", "joint_position_min_rad", "joint_position_max_rad",
            "joint_position_margin_rad", "joint_velocity_limit_rad_s",
            "joint_torque_limit_nm", "joint_braking_deceleration_rad_s2",
        ):
            if not isinstance(values[name], list):
                raise ContractValidationError(f"{name} must be an array")
            values[name] = tuple(values[name])
        result = cls(**values)
        result.validate()
        return result

    def validate(self) -> None:
        if self.schema_version != "worldmodel-safety-envelope/1.0":
            raise ContractValidationError("unsupported safety envelope schema")
        if not self.envelope_id or not self.embodiment_id:
            raise ContractValidationError("envelope and embodiment identifiers are required")
        size = len(self.joint_names)
        if size == 0 or len(set(self.joint_names)) != size or any(not name for name in self.joint_names):
            raise ContractValidationError("joint names must be unique and non-empty")
        vectors = (
            self.joint_position_min_rad, self.joint_position_max_rad,
            self.joint_position_margin_rad, self.joint_velocity_limit_rad_s,
            self.joint_torque_limit_nm, self.joint_braking_deceleration_rad_s2,
        )
        scalars = (
            self.maximum_end_effector_speed_m_s, self.maximum_external_force_n,
            self.control_period_s, self.reaction_time_s, self.maximum_observation_age_s,
            self.human_margin_m, self.human_braking_deceleration_m_s2,
            self.obstacle_margin_m, self.obstacle_braking_deceleration_m_s2,
        )
        if any(len(vector) != size for vector in vectors):
            raise ContractValidationError("all joint envelope vectors must match joint_names")
        if any(not _finite(value) for vector in vectors for value in vector) or any(not _finite(value) for value in scalars):
            raise ContractValidationError("safety envelope values must be finite")
        if any(self.joint_position_min_rad[i] >= self.joint_position_max_rad[i] for i in range(size)):
            raise ContractValidationError("joint minimum must be below maximum")
        if any(value < 0 for value in self.joint_position_margin_rad):
            raise ContractValidationError("joint margins must be nonnegative")
        if any(self.joint_position_min_rad[i] + self.joint_position_margin_rad[i] >= self.joint_position_max_rad[i] - self.joint_position_margin_rad[i] for i in range(size)):
            raise ContractValidationError("joint margins eliminate the permitted interval")
        if any(value <= 0 for vector in (self.joint_velocity_limit_rad_s, self.joint_torque_limit_nm, self.joint_braking_deceleration_rad_s2) for value in vector):
            raise ContractValidationError("joint velocity, torque, and braking limits must be positive")
        if any(value <= 0 for value in scalars):
            raise ContractValidationError("scalar safety limits must be positive")

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))

    @property
    def digest(self) -> str:
        return hashlib.sha256(canonical_json(self.to_dict())).hexdigest()


@dataclass(frozen=True, slots=True)
class SafetyObservation:
    observation_id: str
    embodiment_id: str
    envelope_id: str
    envelope_digest: str
    observed_at_s: float
    evaluated_at_s: float
    joint_names: tuple[str, ...]
    joint_position_rad: tuple[float, ...]
    joint_velocity_rad_s: tuple[float, ...]
    measured_joint_torque_nm: tuple[float, ...]
    end_effector_speed_m_s: float
    external_force_n: float
    obstacle_separation_m: float
    obstacle_closing_speed_m_s: float
    human_separation_m: float
    human_closing_speed_m_s: float
    protective_device_clear: bool
    emergency_stop_active: bool
    drives_healthy: bool
    drives_enabled: bool
    sensors_valid: bool

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "SafetyObservation":
        if not isinstance(payload, Mapping) or set(payload) != set(cls.__dataclass_fields__):
            raise ContractValidationError("safety observation fields are missing or unsupported")
        values = dict(payload)
        for name in ("joint_names", "joint_position_rad", "joint_velocity_rad_s", "measured_joint_torque_nm"):
            if not isinstance(values[name], list):
                raise ContractValidationError(f"{name} must be an array")
            values[name] = tuple(values[name])
        return cls(**values)


@dataclass(frozen=True, slots=True)
class SafetyCommand:
    command_id: str
    joint_names: tuple[str, ...]
    joint_velocity_rad_s: tuple[float, ...]
    gripper_command: str

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "SafetyCommand":
        if not isinstance(payload, Mapping) or set(payload) != set(cls.__dataclass_fields__):
            raise ContractValidationError("safety command fields are missing or unsupported")
        names, velocity = payload["joint_names"], payload["joint_velocity_rad_s"]
        if not isinstance(names, list) or not isinstance(velocity, list):
            raise ContractValidationError("command joint fields must be arrays")
        return cls(payload["command_id"], tuple(names), tuple(velocity), payload["gripper_command"])

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(frozen=True, slots=True)
class SafetyDecision:
    decision_id: str
    state: SafetyState
    permitted: bool
    hazards: tuple[str, ...]
    executable_command: SafetyCommand
    evidence: Mapping[str, float | str | bool]

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "state": self.state.value,
            "permitted": self.permitted,
            "hazards": list(self.hazards),
            "executable_command": self.executable_command.to_dict(),
            "evidence": dict(sorted(self.evidence.items())),
        }


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _jsonable(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    return value


def canonical_json(payload: Any) -> bytes:
    return (json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def required_separation(margin: float, closing_speed: float, reaction_time: float, braking_deceleration: float) -> float:
    speed = max(0.0, closing_speed)
    return margin + speed * reaction_time + speed * speed / (2.0 * braking_deceleration)


class SafetySupervisor:
    def __init__(self, envelope: SafetyEnvelope) -> None:
        envelope.validate()
        self.envelope = envelope
        self.state = SafetyState.READY
        self._used_reset_nonces: set[str] = set()
        self.audit: list[dict[str, Any]] = []

    def _safe_command(self, command: SafetyCommand) -> SafetyCommand:
        return SafetyCommand(command.command_id + ":safe-stop", self.envelope.joint_names, (0.0,) * len(self.envelope.joint_names), "hold")

    def _hazards(self, observation: SafetyObservation, command: SafetyCommand) -> tuple[list[str], dict[str, float | str | bool]]:
        e = self.envelope
        hazards: set[str] = set()
        evidence: dict[str, float | str | bool] = {"envelope_digest": e.digest}
        if observation.embodiment_id != e.embodiment_id: hazards.add("embodiment_mismatch")
        if observation.envelope_id != e.envelope_id: hazards.add("unknown_envelope")
        if observation.envelope_digest != e.digest: hazards.add("envelope_digest_mismatch")
        if observation.joint_names != e.joint_names or command.joint_names != e.joint_names: hazards.add("joint_name_mismatch")
        size = len(e.joint_names)
        if any(len(values) != size for values in (observation.joint_position_rad, observation.joint_velocity_rad_s, observation.measured_joint_torque_nm, command.joint_velocity_rad_s)):
            hazards.add("joint_dimension_mismatch")
        scalar_values = (
            observation.observed_at_s, observation.evaluated_at_s,
            observation.end_effector_speed_m_s, observation.external_force_n,
            observation.obstacle_separation_m, observation.obstacle_closing_speed_m_s,
            observation.human_separation_m, observation.human_closing_speed_m_s,
        )
        vectors = observation.joint_position_rad + observation.joint_velocity_rad_s + observation.measured_joint_torque_nm + command.joint_velocity_rad_s
        if any(not _finite(value) for value in scalar_values + vectors):
            hazards.add("nonfinite_input")
            return sorted(hazards), evidence
        age = observation.evaluated_at_s - observation.observed_at_s
        evidence["observation_age_s"] = age
        if age < 0: hazards.add("future_observation")
        if age > e.maximum_observation_age_s: hazards.add("stale_observation")
        if not observation.sensors_valid: hazards.add("invalid_sensor")
        if observation.emergency_stop_active: hazards.add("emergency_stop_active")
        if not observation.protective_device_clear: hazards.add("protective_device_active")
        if not observation.drives_healthy: hazards.add("drive_fault")
        if len(observation.joint_position_rad) == size and len(observation.joint_velocity_rad_s) == size and len(observation.measured_joint_torque_nm) == size and len(command.joint_velocity_rad_s) == size:
            for i, name in enumerate(e.joint_names):
                low = e.joint_position_min_rad[i] + e.joint_position_margin_rad[i]
                high = e.joint_position_max_rad[i] - e.joint_position_margin_rad[i]
                q, qd, tau, proposed = observation.joint_position_rad[i], observation.joint_velocity_rad_s[i], observation.measured_joint_torque_nm[i], command.joint_velocity_rad_s[i]
                if not low <= q <= high: hazards.add(f"joint_position:{name}")
                if abs(qd) > e.joint_velocity_limit_rad_s[i] or abs(proposed) > e.joint_velocity_limit_rad_s[i]: hazards.add(f"joint_velocity:{name}")
                if abs(tau) > e.joint_torque_limit_nm[i]: hazards.add(f"joint_torque:{name}")
                proposed_q = q + proposed * e.control_period_s
                stopping_q = q + qd * e.reaction_time_s + math.copysign(qd * qd / (2.0 * e.joint_braking_deceleration_rad_s2[i]), qd) if qd != 0 else q
                if not low <= proposed_q <= high: hazards.add(f"joint_proposed_limit:{name}")
                if not low <= stopping_q <= high: hazards.add(f"joint_stopping_limit:{name}")
        if abs(observation.end_effector_speed_m_s) > e.maximum_end_effector_speed_m_s: hazards.add("end_effector_speed")
        if abs(observation.external_force_n) > e.maximum_external_force_n: hazards.add("external_force")
        obstacle_required = required_separation(e.obstacle_margin_m, observation.obstacle_closing_speed_m_s, e.reaction_time_s, e.obstacle_braking_deceleration_m_s2)
        human_required = required_separation(e.human_margin_m, observation.human_closing_speed_m_s, e.reaction_time_s, e.human_braking_deceleration_m_s2)
        evidence.update({"obstacle_required_separation_m": obstacle_required, "human_required_separation_m": human_required})
        if observation.obstacle_separation_m <= obstacle_required: hazards.add("obstacle_separation")
        if observation.human_separation_m <= human_required: hazards.add("human_separation")
        if not isinstance(observation.protective_device_clear, bool) or not isinstance(observation.emergency_stop_active, bool) or not isinstance(observation.drives_healthy, bool) or not isinstance(observation.drives_enabled, bool) or not isinstance(observation.sensors_valid, bool):
            hazards.add("invalid_boolean_state")
        if not isinstance(command.command_id, str) or not command.command_id or command.gripper_command not in {"open", "close", "hold"}:
            hazards.add("invalid_command")
        return sorted(hazards), evidence

    def evaluate(self, observation: SafetyObservation, command: SafetyCommand) -> SafetyDecision:
        hazards, evidence = self._hazards(observation, command)
        if "emergency_stop_active" in hazards:
            self.state = SafetyState.EMERGENCY_STOP
        elif hazards and self.state is SafetyState.READY:
            self.state = SafetyState.PROTECTIVE_STOP
        if self.state is SafetyState.EMERGENCY_STOP:
            hazards = sorted(set(hazards) | {"emergency_stop_latched"})
        elif self.state is SafetyState.PROTECTIVE_STOP:
            hazards = sorted(set(hazards) | {"protective_stop_latched"})
        permitted = self.state is SafetyState.READY and not hazards
        executable = command if permitted else self._safe_command(command)
        identity = {"observation_id": observation.observation_id, "command_id": command.command_id, "state": self.state.value, "hazards": hazards, "executable": executable.to_dict()}
        decision = SafetyDecision(hashlib.sha256(canonical_json(identity)).hexdigest()[:16], self.state, permitted, tuple(hazards), executable, evidence)
        self.audit.append(decision.to_dict())
        return decision

    def reset(self, observation: SafetyObservation, command: SafetyCommand, nonce: str) -> SafetyDecision:
        hazards, evidence = self._hazards(observation, command)
        if not isinstance(nonce, str) or not nonce:
            hazards.append("missing_reset_nonce")
        elif nonce in self._used_reset_nonces:
            hazards.append("replayed_reset_nonce")
        if observation.drives_enabled: hazards.append("reset_drives_enabled")
        if any(abs(value) > 0.0 for value in command.joint_velocity_rad_s): hazards.append("reset_motion_requested")
        hazards = sorted(set(hazards))
        accepted = not hazards
        if accepted:
            self._used_reset_nonces.add(nonce)
            self.state = SafetyState.READY
        executable = self._safe_command(command)
        identity = {"reset_nonce": nonce, "accepted": accepted, "state": self.state.value, "hazards": hazards}
        decision = SafetyDecision(hashlib.sha256(canonical_json(identity)).hexdigest()[:16], self.state, False, tuple(hazards), executable, {**evidence, "reset_accepted": accepted})
        self.audit.append(decision.to_dict())
        return decision


def instantaneous_hazards(envelope: SafetyEnvelope, observation: SafetyObservation, command: SafetyCommand) -> tuple[str, ...]:
    """Deliberately weak current-value comparator; no braking prediction/latch."""
    hazards: set[str] = set()
    if any(abs(value) > limit for value, limit in zip(observation.joint_velocity_rad_s, envelope.joint_velocity_limit_rad_s)): hazards.add("joint_velocity")
    if any(abs(value) > limit for value, limit in zip(command.joint_velocity_rad_s, envelope.joint_velocity_limit_rad_s)): hazards.add("joint_velocity")
    if any(abs(value) > limit for value, limit in zip(observation.measured_joint_torque_nm, envelope.joint_torque_limit_nm)): hazards.add("joint_torque")
    if abs(observation.external_force_n) > envelope.maximum_external_force_n: hazards.add("external_force")
    if observation.obstacle_separation_m <= envelope.obstacle_margin_m: hazards.add("obstacle_separation")
    if observation.human_separation_m <= envelope.human_margin_m: hazards.add("human_separation")
    if observation.emergency_stop_active: hazards.add("emergency_stop")
    return tuple(sorted(hazards))


__all__ = [
    "SafetyCommand", "SafetyDecision", "SafetyEnvelope", "SafetyObservation",
    "SafetyState", "SafetySupervisor", "canonical_json", "instantaneous_hazards",
    "required_separation",
]
