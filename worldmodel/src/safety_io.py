"""Hardware-agnostic safety I/O gateway and emulated-HIL monitors."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
from dataclasses import dataclass
from typing import Any, Mapping

from .contracts import ContractValidationError
from .safety import (
    SafetyCommand, SafetyDecision, SafetyEnvelope, SafetyObservation,
    SafetyState, SafetySupervisor, canonical_json,
)


def _digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def _without_digest(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if key != "payload_digest"}


def attach_digest(payload: Mapping[str, Any]) -> dict[str, Any]:
    result = json.loads(json.dumps(payload))
    result["payload_digest"] = _digest(result)
    return result


@dataclass(frozen=True, slots=True)
class SafetyIOConfig:
    schema_version: str
    protocol_version: str
    controller_id: str
    maximum_input_age_s: float
    maximum_ack_latency_s: float
    stuck_frame_count: int
    braking_velocity_tolerance_rad_s: tuple[float, ...]

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "SafetyIOConfig":
        if not isinstance(payload, Mapping) or set(payload) != set(cls.__dataclass_fields__):
            raise ContractValidationError("safety I/O configuration fields are missing or unsupported")
        values = dict(payload)
        if not isinstance(values["braking_velocity_tolerance_rad_s"], list):
            raise ContractValidationError("braking tolerance must be an array")
        values["braking_velocity_tolerance_rad_s"] = tuple(values["braking_velocity_tolerance_rad_s"])
        result = cls(**values)
        if result.schema_version != "worldmodel-safety-io-config/1.0" or result.protocol_version != "worldmodel-safety-io/1.0":
            raise ContractValidationError("unsupported safety I/O protocol")
        if not result.controller_id or result.maximum_input_age_s <= 0 or result.maximum_ack_latency_s <= 0 or result.stuck_frame_count < 2:
            raise ContractValidationError("invalid safety I/O timing or identity configuration")
        if any(not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in result.braking_velocity_tolerance_rad_s):
            raise ContractValidationError("invalid braking velocity tolerance")
        return result


@dataclass(frozen=True, slots=True)
class SafetyDispatch:
    protocol_version: str
    controller_id: str
    frame_sequence: int
    decision_id: str
    command: SafetyCommand
    protective_stop_request: bool
    supervisor_state: str
    hazards: tuple[str, ...]
    dispatched_at_s: float
    payload_digest: str

    def unsigned_dict(self) -> dict[str, Any]:
        return {
            "protocol_version": self.protocol_version,
            "controller_id": self.controller_id,
            "frame_sequence": self.frame_sequence,
            "decision_id": self.decision_id,
            "command": self.command.to_dict(),
            "protective_stop_request": self.protective_stop_request,
            "supervisor_state": self.supervisor_state,
            "hazards": list(self.hazards),
            "dispatched_at_s": self.dispatched_at_s,
        }

    def to_dict(self) -> dict[str, Any]:
        return {**self.unsigned_dict(), "payload_digest": self.payload_digest}


@dataclass(frozen=True, slots=True)
class AckResult:
    accepted: bool
    hazards: tuple[str, ...]
    protective_stop_request: bool
    safe_command: SafetyCommand

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "hazards": list(self.hazards),
            "protective_stop_request": self.protective_stop_request,
            "safe_command": self.safe_command.to_dict(),
        }


FRAME_FIELDS = {
    "protocol_version", "controller_id", "frame_id", "sequence",
    "hardware_time_s", "received_time_s", "heartbeat", "embodiment_id",
    "envelope_id", "envelope_digest", "joint_names", "joint_position_rad",
    "joint_velocity_rad_s", "joint_torque_nm", "end_effector_speed_m_s",
    "external_force_n", "obstacle_separation_m", "obstacle_closing_speed_m_s",
    "human_separation_m", "human_closing_speed_m_s", "emergency_a",
    "emergency_b", "protective_clear_a", "protective_clear_b",
    "drives_healthy", "drives_enabled", "sensors_valid", "payload_digest",
}


ACK_FIELDS = {
    "protocol_version", "controller_id", "ack_id", "frame_sequence",
    "decision_id", "command_accepted", "protective_stop_observed",
    "controller_time_s", "measured_joint_velocity_rad_s", "payload_digest",
}


class SafetyIOGateway:
    def __init__(self, config: SafetyIOConfig, envelope: SafetyEnvelope) -> None:
        if len(config.braking_velocity_tolerance_rad_s) != len(envelope.joint_names):
            raise ContractValidationError("braking tolerances must match the safety envelope")
        self.config = config
        self.envelope = envelope
        self.supervisor = SafetySupervisor(envelope)
        self.last_sequence: int | None = None
        self.last_hardware_time_s: float | None = None
        self.last_observation: SafetyObservation | None = None
        self.last_command: SafetyCommand | None = None
        self.last_fingerprint: str | None = None
        self.repeated_frames = 0
        self.outstanding: dict[str, SafetyDispatch] = {}
        self.acked: set[str] = set()
        self.stop_initial_velocity: dict[str, tuple[float, ...]] = {}
        self.last_dispatch: SafetyDispatch | None = None
        self.audit: list[dict[str, Any]] = []

    def _fallback_observation(self, frame: Mapping[str, Any], now: float) -> SafetyObservation:
        n = len(self.envelope.joint_names)
        return SafetyObservation(
            str(frame.get("frame_id", "invalid-frame")), self.envelope.embodiment_id,
            self.envelope.envelope_id, self.envelope.digest, now, now,
            self.envelope.joint_names, (0.0,) * n, (0.0,) * n, (0.0,) * n,
            0.0, 0.0, 10.0, 0.0, 10.0, 0.0,
            False, bool(frame.get("emergency_a", False) or frame.get("emergency_b", False)),
            False, bool(frame.get("drives_enabled", False)), False,
        )

    def _observation(self, frame: Mapping[str, Any]) -> SafetyObservation:
        return SafetyObservation(
            str(frame["frame_id"]), str(frame["embodiment_id"]), str(frame["envelope_id"]),
            str(frame["envelope_digest"]), float(frame["hardware_time_s"]), float(frame["received_time_s"]),
            tuple(frame["joint_names"]), tuple(frame["joint_position_rad"]),
            tuple(frame["joint_velocity_rad_s"]), tuple(frame["joint_torque_nm"]),
            frame["end_effector_speed_m_s"], frame["external_force_n"],
            frame["obstacle_separation_m"], frame["obstacle_closing_speed_m_s"],
            frame["human_separation_m"], frame["human_closing_speed_m_s"],
            bool(frame["protective_clear_a"] and frame["protective_clear_b"]),
            bool(frame["emergency_a"] or frame["emergency_b"]),
            bool(frame["drives_healthy"]), bool(frame["drives_enabled"]), bool(frame["sensors_valid"]),
        )

    def _frame_hazards(self, frame: Mapping[str, Any]) -> list[str]:
        hazards: set[str] = set()
        if set(frame) != FRAME_FIELDS:
            return ["frame_schema"]
        if frame.get("payload_digest") != _digest(_without_digest(frame)): hazards.add("frame_digest")
        if frame.get("protocol_version") != self.config.protocol_version: hazards.add("protocol_identity")
        if frame.get("controller_id") != self.config.controller_id: hazards.add("controller_identity")
        if frame.get("embodiment_id") != self.envelope.embodiment_id: hazards.add("embodiment_identity")
        if frame.get("envelope_id") != self.envelope.envelope_id or frame.get("envelope_digest") != self.envelope.digest: hazards.add("envelope_identity")
        sequence = frame.get("sequence")
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            hazards.add("invalid_sequence")
        elif self.last_sequence is not None:
            if sequence == self.last_sequence: hazards.add("duplicate_sequence")
            elif sequence < self.last_sequence: hazards.add("reordered_sequence")
            elif sequence > self.last_sequence + 1: hazards.add("skipped_sequence")
        hardware_time, received_time = frame.get("hardware_time_s"), frame.get("received_time_s")
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in (hardware_time, received_time)):
            hazards.add("invalid_time")
        else:
            age = received_time - hardware_time
            if age < 0: hazards.add("future_frame")
            if age > self.config.maximum_input_age_s: hazards.add("stale_frame")
            if self.last_hardware_time_s is not None and hardware_time <= self.last_hardware_time_s: hazards.add("nonmonotonic_hardware_time")
        if frame.get("heartbeat") is not True: hazards.add("heartbeat_loss")
        if frame.get("emergency_a") != frame.get("emergency_b"): hazards.add("emergency_channel_disagreement")
        if frame.get("protective_clear_a") != frame.get("protective_clear_b"): hazards.add("protective_channel_disagreement")
        vector_fields = ("joint_names", "joint_position_rad", "joint_velocity_rad_s", "joint_torque_nm")
        n = len(self.envelope.joint_names)
        if any(not isinstance(frame.get(name), list) or len(frame[name]) != n for name in vector_fields):
            hazards.add("frame_dimension")
        numeric_fields = (
            "end_effector_speed_m_s", "external_force_n", "obstacle_separation_m",
            "obstacle_closing_speed_m_s", "human_separation_m", "human_closing_speed_m_s",
        )
        values = [frame.get(name) for name in numeric_fields]
        for name in ("joint_position_rad", "joint_velocity_rad_s", "joint_torque_nm"):
            if isinstance(frame.get(name), list): values.extend(frame[name])
        if any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in values): hazards.add("frame_nonfinite")
        if frame.get("sensors_valid") is not True: hazards.add("invalid_sensor")
        return sorted(hazards)

    def ingest(self, frame: Mapping[str, Any], proposed: SafetyCommand) -> SafetyDispatch:
        hazards = self._frame_hazards(frame)
        now = frame.get("received_time_s") if isinstance(frame.get("received_time_s"), (int, float)) and math.isfinite(frame["received_time_s"]) else 0.0
        try:
            obs = self._observation(frame) if not any(item in hazards for item in ("frame_schema", "frame_dimension", "frame_nonfinite", "invalid_time")) else self._fallback_observation(frame, float(now))
        except (KeyError, TypeError, ValueError):
            hazards.append("frame_conversion")
            obs = self._fallback_observation(frame, float(now))
        if not hazards:
            fingerprint_payload = {
                key: frame[key] for key in (
                    "joint_position_rad", "joint_velocity_rad_s", "joint_torque_nm",
                    "external_force_n", "obstacle_separation_m", "human_separation_m",
                )
            }
            fingerprint = _digest(fingerprint_payload)
            moving = self.last_command is not None and any(abs(value) > 0 for value in self.last_command.joint_velocity_rad_s)
            self.repeated_frames = self.repeated_frames + 1 if fingerprint == self.last_fingerprint and moving else 0
            self.last_fingerprint = fingerprint
            if self.repeated_frames >= self.config.stuck_frame_count - 1:
                hazards.append("stuck_sensor_vector")
        if hazards:
            obs = dataclasses.replace(obs, sensors_valid=False)
        decision = self.supervisor.evaluate(obs, proposed)
        combined = tuple(sorted(set(hazards) | set(decision.hazards)))
        stop = bool(combined) or not decision.permitted
        executable = decision.executable_command if stop else proposed
        if stop and any(executable.joint_velocity_rad_s):
            executable = SafetyCommand(proposed.command_id + ":gateway-stop", self.envelope.joint_names, (0.0,) * len(self.envelope.joint_names), "hold")
        unsigned = {
            "protocol_version": self.config.protocol_version,
            "controller_id": self.config.controller_id,
            "frame_sequence": int(frame.get("sequence", -1)) if isinstance(frame.get("sequence"), int) else -1,
            "decision_id": decision.decision_id,
            "command": executable.to_dict(),
            "protective_stop_request": stop,
            "supervisor_state": decision.state.value,
            "hazards": list(combined),
            "dispatched_at_s": float(now),
        }
        dispatch = SafetyDispatch(
            unsigned["protocol_version"], unsigned["controller_id"], unsigned["frame_sequence"],
            unsigned["decision_id"], executable, stop, unsigned["supervisor_state"], combined,
            unsigned["dispatched_at_s"], _digest(unsigned),
        )
        if not hazards:
            self.last_sequence = int(frame["sequence"])
            self.last_hardware_time_s = float(frame["hardware_time_s"])
        self.last_observation = obs
        self.last_command = executable
        self.outstanding[dispatch.decision_id] = dispatch
        self.last_dispatch = dispatch
        if stop:
            self.stop_initial_velocity[dispatch.decision_id] = tuple(obs.joint_velocity_rad_s)
        self.audit.append({"event": "dispatch", **dispatch.to_dict()})
        return dispatch

    def _ack_fault(self, hazards: set[str], dispatch: SafetyDispatch) -> AckResult:
        if self.last_observation is not None:
            invalid = dataclasses.replace(self.last_observation, sensors_valid=False)
            self.supervisor.evaluate(invalid, dispatch.command)
        safe = SafetyCommand(dispatch.command.command_id + ":ack-stop", self.envelope.joint_names, (0.0,) * len(self.envelope.joint_names), "hold")
        result = AckResult(False, tuple(sorted(hazards)), True, safe)
        self.audit.append({"event": "ack_refused", **result.to_dict()})
        return result

    def validate_ack(self, ack: Mapping[str, Any], received_at_s: float) -> AckResult:
        hazards: set[str] = set()
        if not isinstance(ack, Mapping) or set(ack) != ACK_FIELDS:
            dummy = next(iter(self.outstanding.values()), None)
            if dummy is None:
                raise ContractValidationError("no outstanding dispatch for malformed acknowledgement")
            return self._ack_fault({"ack_schema"}, dummy)
        decision_id = ack.get("decision_id")
        dispatch = self.outstanding.get(str(decision_id))
        if dispatch is None:
            dispatch = next(iter(self.outstanding.values()), self.last_dispatch)
            if dispatch is None:
                raise ContractValidationError("acknowledgement has no outstanding dispatch")
            hazards.add("wrong_ack_decision")
        if ack.get("payload_digest") != _digest(_without_digest(ack)): hazards.add("ack_digest")
        if ack.get("protocol_version") != self.config.protocol_version or ack.get("controller_id") != self.config.controller_id: hazards.add("ack_identity")
        if ack.get("ack_id") in self.acked: hazards.add("duplicate_ack")
        if ack.get("frame_sequence") != dispatch.frame_sequence: hazards.add("wrong_ack_sequence")
        controller_time = ack.get("controller_time_s")
        if not isinstance(controller_time, (int, float)) or not math.isfinite(controller_time) or received_at_s - dispatch.dispatched_at_s > self.config.maximum_ack_latency_s:
            hazards.add("late_ack")
        if ack.get("command_accepted") is not True: hazards.add("command_not_accepted")
        if dispatch.protective_stop_request and ack.get("protective_stop_observed") is not True: hazards.add("stop_request_unobserved")
        velocities = ack.get("measured_joint_velocity_rad_s")
        if not isinstance(velocities, list) or len(velocities) != len(self.envelope.joint_names) or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in velocities):
            hazards.add("ack_velocity_invalid")
        elif dispatch.protective_stop_request:
            elapsed = max(0.0, float(controller_time) - dispatch.dispatched_at_s)
            initial = self.stop_initial_velocity.get(dispatch.decision_id, (0.0,) * len(velocities))
            for i, measured in enumerate(velocities):
                allowed = max(0.0, abs(initial[i]) - self.envelope.joint_braking_deceleration_rad_s2[i] * elapsed) + self.config.braking_velocity_tolerance_rad_s[i]
                if abs(measured) > allowed:
                    hazards.add(f"insufficient_braking:{self.envelope.joint_names[i]}")
        if hazards:
            return self._ack_fault(hazards, dispatch)
        self.acked.add(str(ack["ack_id"]))
        self.outstanding.pop(dispatch.decision_id, None)
        result = AckResult(True, (), dispatch.protective_stop_request, dispatch.command)
        self.audit.append({"event": "ack_accepted", **result.to_dict()})
        return result

    def acknowledgement_timeout(self, now_s: float) -> list[AckResult]:
        results = []
        for dispatch in list(self.outstanding.values()):
            if now_s - dispatch.dispatched_at_s > self.config.maximum_ack_latency_s:
                results.append(self._ack_fault({"missing_ack"}, dispatch))
                self.outstanding.pop(dispatch.decision_id, None)
        return results


__all__ = [
    "ACK_FIELDS", "FRAME_FIELDS", "AckResult", "SafetyDispatch", "SafetyIOConfig",
    "SafetyIOGateway", "attach_digest",
]
