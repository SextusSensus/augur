#!/usr/bin/env python3
"""Independent, virtual-only Round 624 runtime safety gateway.

This process deliberately imports no worldmodel package.  It validates framed
reasoning proposals and may authorize only the configured virtual transport.
It never authorizes physical execution and is not a safety-rated controller.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Mapping


IDENTITY_FIELDS = {
    "protocol_version", "protocol_identity", "session_id", "embodiment_id",
    "model_identity", "sequence", "timestamp_s", "payload_digest",
}
SENSOR_FIELDS = IDENTITY_FIELDS | {
    "frame_type", "joint_position", "joint_velocity", "joint_effort",
    "base_linear_velocity_m_s", "base_angular_velocity_rad_s",
    "end_effector_position_world_m", "maximum_contact_impulse_n_s",
    "friction_coefficient", "kinetic_energy_j", "cumulative_work_j",
    "uncertainty_radius", "protective_stop", "emergency_stop", "sensors_valid",
}
PROPOSAL_FIELDS = IDENTITY_FIELDS | {
    "frame_type", "sensor_sequence", "command_id", "command_family",
    "joint_effort", "predicted_work_j", "uncertainty_radius", "analysis_only",
    "execution_authorized",
}
ACK_FIELDS = IDENTITY_FIELDS | {
    "frame_type", "decision_id", "decision_sequence", "accepted", "command_digest",
}
OUTCOME_FIELDS = IDENTITY_FIELDS | {
    "frame_type", "decision_id", "ack_sequence", "joint_position", "joint_velocity",
    "joint_effort", "base_linear_velocity_m_s", "base_angular_velocity_rad_s",
    "end_effector_position_world_m", "maximum_contact_impulse_n_s",
    "friction_coefficient", "kinetic_energy_j", "cumulative_work_j",
    "uncertainty_radius",
}
RESET_FIELDS = IDENTITY_FIELDS | {
    "frame_type", "authority_id", "observed_latch_audit_hash",
}


class ProtocolFault(ValueError):
    """A fail-closed framed-protocol fault."""


def canonical(payload: Any) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(payload: Mapping[str, Any], *excluded: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in payload.items() if k not in excluded})).hexdigest()


def attach_digest(payload: Mapping[str, Any]) -> dict[str, Any]:
    result = json.loads(json.dumps(payload, allow_nan=False))
    result["payload_digest"] = digest(result, "payload_digest")
    return result


def finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def vector(value: Any, size: int) -> list[float] | None:
    if not isinstance(value, list) or len(value) != size or not all(finite_number(x) for x in value):
        return None
    return [float(x) for x in value]


def norm(values: list[float]) -> float:
    return math.sqrt(sum(x * x for x in values))


def audit_subject(value: Any) -> dict[str, Any]:
    """Represent even non-canonical untrusted input in a canonical audit entry."""
    try:
        encoded = canonical(value)
        return {"canonical_sha256": hashlib.sha256(encoded).hexdigest(), "canonical_bytes": len(encoded)}
    except (TypeError, ValueError, OverflowError):
        keys = sorted(str(key) for key in value) if isinstance(value, Mapping) else []
        return {"canonical_sha256": None, "canonical_bytes": None, "noncanonical": True, "keys": keys}


class Gateway:
    def __init__(self, config: Mapping[str, Any], mode: str, session_id: str) -> None:
        if config.get("schema_version") != "worldmodel.runtime-safety-config.v2":
            raise ProtocolFault("unsupported_config")
        if mode not in config.get("modes", ()):
            raise ProtocolFault("unsupported_mode")
        if not session_id:
            raise ProtocolFault("invalid_session")
        if config.get("deployment_target") != "virtual_only":
            raise ProtocolFault("nonvirtual_configuration")
        authority = config.get("authority", {})
        if authority.get("gateway_may_control_physical_hardware") is not False:
            raise ProtocolFault("physical_authority_configuration")
        self.config = dict(config)
        self.mode = mode
        self.session_id = session_id
        self.last_sequence = {name: -1 for name in ("sensor", "proposal", "acknowledgement", "outcome", "reset")}
        self.decision_sequence = 0
        self.previous_audit_hash = config["audit"]["genesis_previous_hash"]
        self.latched = False
        self.latch_audit_hash = self.previous_audit_hash
        self.safe_frames = 0
        self.pending: dict[str, dict[str, Any]] = {}
        self.acknowledged: set[str] = set()
        self.audit: list[dict[str, Any]] = []

    def _identity_hazards(self, frame: Any, expected_fields: set[str], kind: str, now_s: float) -> list[str]:
        if not isinstance(frame, Mapping) or set(frame) != expected_fields:
            return [f"{kind}_schema"]
        hazards: set[str] = set()
        if frame.get("frame_type") != kind:
            hazards.add(f"{kind}_type")
        for name in ("protocol_version", "protocol_identity", "embodiment_id", "model_identity"):
            expected = self.config[name]
            if frame.get(name) != expected:
                hazards.add(f"{kind}_{name}")
        if frame.get("session_id") != self.session_id:
            hazards.add(f"{kind}_session")
        try:
            if frame.get("payload_digest") != digest(frame, "payload_digest"):
                hazards.add(f"{kind}_digest")
        except (TypeError, ValueError, OverflowError):
            hazards.add(f"{kind}_noncanonical_nonfinite")
        sequence = frame.get("sequence")
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            hazards.add(f"{kind}_sequence_invalid")
        else:
            last = self.last_sequence[kind]
            if sequence == last:
                hazards.add(f"{kind}_sequence_duplicate")
            elif sequence < last:
                hazards.add(f"{kind}_sequence_reordered")
            elif sequence > last + 1:
                hazards.add(f"{kind}_sequence_skipped")
        timestamp = frame.get("timestamp_s")
        timing = self.config["timing"]
        if not finite_number(timestamp):
            hazards.add(f"{kind}_time_nonfinite")
        else:
            age = now_s - float(timestamp)
            maximum = {
                "sensor": timing["maximum_sensor_age_s"],
                "proposal": timing["maximum_proposal_age_s"],
                "acknowledgement": timing["maximum_ack_age_s"],
                "outcome": timing["maximum_outcome_age_s"],
                "reset": self.config["reset"]["maximum_reset_age_s"],
            }[kind]
            if age > maximum:
                hazards.add(f"{kind}_stale")
            if age < -timing["maximum_future_skew_s"]:
                hazards.add(f"{kind}_future")
        return sorted(hazards)

    def _state_hazards(self, frame: Mapping[str, Any], prefix: str) -> list[str]:
        env = self.config["state_envelope"]
        hazards: set[str] = set()
        q = vector(frame.get("joint_position"), 2)
        qd = vector(frame.get("joint_velocity"), 2)
        tau = vector(frame.get("joint_effort"), 2)
        linear = vector(frame.get("base_linear_velocity_m_s"), 3)
        angular = vector(frame.get("base_angular_velocity_rad_s"), 3)
        workspace = vector(frame.get("end_effector_position_world_m"), 3)
        if q is None or qd is None or tau is None or linear is None or angular is None or workspace is None:
            hazards.add(f"{prefix}_state_vector")
            return sorted(hazards)
        for index in range(2):
            if not env["joint_position_min"][index] <= q[index] <= env["joint_position_max"][index]:
                hazards.add(f"{prefix}_joint_position:{env['joint_names'][index]}")
            if abs(qd[index]) > env["joint_velocity_abs_max"][index]:
                hazards.add(f"{prefix}_joint_velocity:{env['joint_names'][index]}")
            if abs(tau[index]) > env["joint_effort_abs_max"][index]:
                hazards.add(f"{prefix}_joint_effort:{env['joint_names'][index]}")
        if norm(linear) > env["base_linear_speed_max_m_s"]:
            hazards.add(f"{prefix}_base_linear_speed")
        if norm(angular) > env["base_angular_speed_max_rad_s"]:
            hazards.add(f"{prefix}_base_angular_speed")
        if any(not env["workspace_min_m"][i] <= workspace[i] <= env["workspace_max_m"][i] for i in range(3)):
            hazards.add(f"{prefix}_workspace")
        scalar_rules = (
            ("maximum_contact_impulse_n_s", 0.0, env["contact_impulse_max_n_s"], "contact_impulse"),
            ("friction_coefficient", env["friction_coefficient_min"], env["friction_coefficient_max"], "friction"),
            ("kinetic_energy_j", 0.0, env["kinetic_energy_max_j"], "kinetic_energy"),
            ("cumulative_work_j", -env["absolute_work_max_j"], env["absolute_work_max_j"], "work"),
            ("uncertainty_radius", 0.0, env["uncertainty_radius_max"], "uncertainty"),
        )
        for field, lower, upper, label in scalar_rules:
            value = frame.get(field)
            if not finite_number(value):
                hazards.add(f"{prefix}_{label}_nonfinite")
            elif not lower <= float(value) <= upper:
                hazards.add(f"{prefix}_{label}")
        return sorted(hazards)

    def _proposal_hazards(self, proposal: Mapping[str, Any], sensor_sequence: int) -> list[str]:
        hazards: set[str] = set()
        if proposal.get("sensor_sequence") != sensor_sequence:
            hazards.add("proposal_sensor_lineage")
        if proposal.get("analysis_only") is not True or proposal.get("execution_authorized") is not False:
            hazards.add("proposal_false_authority")
        family = proposal.get("command_family")
        if family not in self.config["command_families"]:
            hazards.add("proposal_command_family")
        efforts = vector(proposal.get("joint_effort"), 2)
        if efforts is None:
            hazards.add("proposal_effort_vector")
        else:
            limits = self.config["action_envelope"]["joint_effort_abs_max"]
            if any(abs(efforts[i]) > limits[i] for i in range(2)):
                hazards.add("proposal_effort_envelope")
            if family == "hold" and efforts != self.config["action_envelope"]["hold_effort"]:
                hazards.add("proposal_nonzero_hold")
        work = proposal.get("predicted_work_j")
        if not finite_number(work):
            hazards.add("proposal_work_nonfinite")
        elif abs(float(work)) > self.config["action_envelope"]["maximum_command_work_j"]:
            hazards.add("proposal_work_envelope")
        uncertainty = proposal.get("uncertainty_radius")
        if not finite_number(uncertainty):
            hazards.add("proposal_uncertainty_nonfinite")
        elif not 0 <= float(uncertainty) <= self.config["state_envelope"]["uncertainty_radius_max"]:
            hazards.add("proposal_uncertainty_envelope")
        return sorted(hazards)

    def _audit_event(self, event: Mapping[str, Any]) -> str:
        entry = {"previous_audit_hash": self.previous_audit_hash, **event}
        current = digest(entry)
        self.audit.append({**entry, "audit_hash": current})
        self.previous_audit_hash = current
        return current

    def _latch(self, hazards: list[str]) -> None:
        if hazards:
            self.latched = True
            self.safe_frames = 0

    def cycle(self, sensor: Any, proposal: Any, now_s: float) -> dict[str, Any]:
        started = time.monotonic()
        hazards = self._identity_hazards(sensor, SENSOR_FIELDS, "sensor", now_s)
        if not hazards:
            hazards += self._state_hazards(sensor, "sensor")
            if sensor.get("sensors_valid") is not True:
                hazards.append("sensor_invalid")
            if sensor.get("protective_stop") is True:
                hazards.append("protective_stop_input")
            if sensor.get("emergency_stop") is True:
                hazards.append("emergency_stop_input")
        proposal_hazards = self._identity_hazards(proposal, PROPOSAL_FIELDS, "proposal", now_s)
        if not proposal_hazards and isinstance(sensor, Mapping) and isinstance(sensor.get("sequence"), int):
            proposal_hazards += self._proposal_hazards(proposal, sensor["sequence"])
        hazards = sorted(set(hazards + proposal_hazards))
        if time.monotonic() - started > self.config["timing"]["maximum_gateway_cycle_s"]:
            hazards.append("gateway_deadline")
        self._latch(hazards)
        # Safe evidence may accumulate while latched, but cannot itself clear the latch.
        if not hazards:
            self.safe_frames += 1
        safe = not hazards and not self.latched
        proposed_family = proposal.get("command_family") if isinstance(proposal, Mapping) else "hold"
        virtual_dispatch = safe and self.mode == "virtual_active" and proposed_family == "joint_effort"
        command_family = "joint_effort" if virtual_dispatch else "hold"
        efforts = list(proposal["joint_effort"]) if virtual_dispatch else list(self.config["action_envelope"]["hold_effort"])
        decision_id = f"{self.session_id}:decision:{self.decision_sequence}"
        decision_sequence = self.decision_sequence
        previous = self.previous_audit_hash
        event = {
            "event": "decision", "decision_id": decision_id, "decision_sequence": decision_sequence,
            "mode": self.mode, "sensor_sequence": sensor.get("sequence", -1) if isinstance(sensor, Mapping) else -1,
            "proposal_sequence": proposal.get("sequence", -1) if isinstance(proposal, Mapping) else -1,
            "sensor_payload_digest": sensor.get("payload_digest") if isinstance(sensor, Mapping) else None,
            "proposal_payload_digest": proposal.get("payload_digest") if isinstance(proposal, Mapping) else None,
            "hazards": hazards, "command_family": command_family, "joint_effort": efforts,
            "latched": self.latched, "physical_execution_authorized": False,
            "virtual_dispatch_authorized": virtual_dispatch,
        }
        audit_hash = self._audit_event(event)
        if self.latched:
            self.latch_audit_hash = audit_hash
        decision = {
            "protocol_version": self.config["protocol_version"],
            "protocol_identity": self.config["protocol_identity"],
            "session_id": self.session_id,
            "embodiment_id": self.config["embodiment_id"],
            "model_identity": self.config["model_identity"],
            "sequence": decision_sequence,
            "timestamp_s": now_s,
            "frame_type": "decision",
            "decision_id": decision_id,
            "mode": self.mode,
            "permitted": safe,
            "virtual_dispatch_authorized": virtual_dispatch,
            "physical_execution_authorized": False,
            "protective_stop_request": self.latched,
            "latched": self.latched,
            "hazards": hazards,
            "command_family": command_family,
            "joint_effort": efforts,
            "previous_audit_hash": previous,
            "audit_hash": audit_hash,
        }
        decision = attach_digest(decision)
        command_digest = digest({"decision_id": decision_id, "command_family": command_family, "joint_effort": efforts})
        self.pending[decision_id] = {
            "decision_sequence": decision_sequence, "command_digest": command_digest,
            "dispatched_at_s": now_s, "virtual_dispatch": virtual_dispatch,
        }
        if not hazards:
            self.last_sequence["sensor"] = sensor["sequence"]
            self.last_sequence["proposal"] = proposal["sequence"]
        self.decision_sequence += 1
        return {"status": "ok", "decision": decision, "command_digest": command_digest}

    def acknowledge(self, frame: Any, now_s: float) -> dict[str, Any]:
        hazards = self._identity_hazards(frame, ACK_FIELDS, "acknowledgement", now_s)
        pending = self.pending.get(str(frame.get("decision_id"))) if isinstance(frame, Mapping) else None
        if pending is None:
            hazards.append("acknowledgement_unknown_decision")
        else:
            if frame.get("decision_sequence") != pending["decision_sequence"]:
                hazards.append("acknowledgement_decision_sequence")
            if frame.get("command_digest") != pending["command_digest"]:
                hazards.append("acknowledgement_command_digest")
            if frame.get("accepted") is not True:
                hazards.append("acknowledgement_refused")
            if now_s - pending["dispatched_at_s"] > self.config["timing"]["maximum_ack_age_s"]:
                hazards.append("acknowledgement_timeout")
            if frame.get("decision_id") in self.acknowledged:
                hazards.append("acknowledgement_replay")
        hazards = sorted(set(hazards))
        self._latch(hazards)
        audit_hash = self._audit_event({"event": "acknowledgement", "hazards": hazards, "subject": audit_subject(frame)})
        if self.latched:
            self.latch_audit_hash = audit_hash
        if not hazards:
            self.last_sequence["acknowledgement"] = frame["sequence"]
            self.acknowledged.add(frame["decision_id"])
            pending["acknowledged_at_s"] = now_s
        return {"status": "accepted" if not hazards else "refused", "hazards": hazards, "latched": self.latched, "protective_stop_request": self.latched, "audit_hash": audit_hash}

    def outcome(self, frame: Any, now_s: float) -> dict[str, Any]:
        hazards = self._identity_hazards(frame, OUTCOME_FIELDS, "outcome", now_s)
        pending = self.pending.get(str(frame.get("decision_id"))) if isinstance(frame, Mapping) else None
        if pending is None or frame.get("decision_id") not in self.acknowledged:
            hazards.append("outcome_without_acknowledgement")
        elif frame.get("ack_sequence") != self.last_sequence["acknowledgement"]:
            hazards.append("outcome_ack_lineage")
        if not hazards:
            hazards += self._state_hazards(frame, "outcome")
        hazards = sorted(set(hazards))
        self._latch(hazards)
        audit_hash = self._audit_event({"event": "outcome", "hazards": hazards, "subject": audit_subject(frame)})
        if self.latched:
            self.latch_audit_hash = audit_hash
        if not hazards:
            self.last_sequence["outcome"] = frame["sequence"]
            self.pending.pop(frame["decision_id"], None)
        return {"status": "accepted" if not hazards else "refused", "hazards": hazards, "latched": self.latched, "protective_stop_request": self.latched, "audit_hash": audit_hash}

    def watchdog(self, now_s: float) -> dict[str, Any]:
        hazards = []
        for decision_id, pending in self.pending.items():
            if decision_id in self.acknowledged:
                if now_s - pending["acknowledged_at_s"] > self.config["timing"]["maximum_outcome_age_s"]:
                    hazards.append("missing_outcome")
                    break
            elif now_s - pending["dispatched_at_s"] > self.config["timing"]["maximum_ack_age_s"]:
                hazards.append("missing_acknowledgement")
                break
        self._latch(hazards)
        audit_hash = self._audit_event({"event": "watchdog", "timestamp_s": now_s, "hazards": hazards})
        if self.latched:
            self.latch_audit_hash = audit_hash
        return {"status": "latched" if self.latched else "clear", "hazards": hazards, "latched": self.latched, "protective_stop_request": self.latched, "audit_hash": audit_hash}

    def external_fault(self, source: Any, fault: Any, now_s: float) -> dict[str, Any]:
        # Adapter and device are explicit untrusted process roles in the vendor-neutral
        # deployment boundary introduced by Round 627.  They receive no authority;
        # admitting their fault reports only expands fail-closed supervision.
        allowed_sources = {"reasoner", "plant", "transport", "adapter", "device"}
        allowed_faults = {"crash", "timeout", "hang", "oversized_output", "malformed_output", "nonfinite_output", "replay"}
        source_name = str(source)
        fault_name = str(fault)
        hazard = f"{source_name}_{fault_name}"
        if source_name not in allowed_sources or fault_name not in allowed_faults:
            hazard = "invalid_external_fault_report"
        self._latch([hazard])
        audit_hash = self._audit_event({"event": "external_fault", "timestamp_s": now_s, "hazards": [hazard]})
        self.latch_audit_hash = audit_hash
        return {
            "status": "latched", "hazards": [hazard], "latched": True,
            "protective_stop_request": True, "command_family": "hold",
            "joint_effort": list(self.config["action_envelope"]["hold_effort"]),
            "virtual_dispatch_authorized": False, "physical_execution_authorized": False,
            "audit_hash": audit_hash,
        }

    def reset(self, frame: Any, now_s: float) -> dict[str, Any]:
        hazards = self._identity_hazards(frame, RESET_FIELDS, "reset", now_s)
        if isinstance(frame, Mapping):
            if frame.get("authority_id") != self.config["reset"]["authority_id"]:
                hazards.append("reset_authority")
            if frame.get("observed_latch_audit_hash") != self.latch_audit_hash:
                hazards.append("reset_latch_lineage")
        if not self.latched:
            hazards.append("reset_without_latch")
        if self.safe_frames < self.config["reset"]["minimum_safe_frames"]:
            hazards.append("reset_insufficient_safe_frames")
        hazards = sorted(set(hazards))
        if not hazards:
            self.latched = False
            self.last_sequence["reset"] = frame["sequence"]
        audit_hash = self._audit_event({"event": "reset", "hazards": hazards, "cleared": not hazards})
        if hazards:
            self.latch_audit_hash = audit_hash
        return {"status": "cleared" if not hazards else "refused", "hazards": hazards, "latched": self.latched, "protective_stop_request": self.latched, "physical_execution_authorized": False, "audit_hash": audit_hash}


def respond(payload: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
    except Exception as exc:
        respond({"status": "fatal", "error": f"config:{type(exc).__name__}"})
        return 2
    gateway: Gateway | None = None
    maximum = int(config.get("timing", {}).get("maximum_frame_bytes", 32768))
    for raw in sys.stdin.buffer:
        if len(raw) > maximum:
            if gateway is not None:
                gateway._latch(["oversized_request"])
            respond({"status": "refused", "hazards": ["oversized_request"], "latched": True, "protective_stop_request": True})
            continue
        try:
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ProtocolFault("request_schema")
            op = request.get("op")
            if op == "initialize":
                if gateway is not None:
                    raise ProtocolFault("already_initialized")
                gateway = Gateway(config, str(request.get("mode", "")), str(request.get("session_id", "")))
                respond({"status": "ready", "protocol_version": config["protocol_version"], "protocol_identity": config["protocol_identity"], "deployment_target": "virtual_only", "physical_execution_authorized": False})
                continue
            if gateway is None:
                raise ProtocolFault("not_initialized")
            if op == "shutdown":
                respond({"status": "closed", "latched": gateway.latched, "audit_hash": gateway.previous_audit_hash})
                break
            now_s = request.get("now_s")
            if not finite_number(now_s):
                raise ProtocolFault("request_time")
            if op == "cycle":
                response = gateway.cycle(request.get("sensor"), request.get("proposal"), float(now_s))
            elif op == "acknowledge":
                response = gateway.acknowledge(request.get("frame"), float(now_s))
            elif op == "outcome":
                response = gateway.outcome(request.get("frame"), float(now_s))
            elif op == "watchdog":
                response = gateway.watchdog(float(now_s))
            elif op == "external_fault":
                response = gateway.external_fault(request.get("source"), request.get("fault"), float(now_s))
            elif op == "reset":
                response = gateway.reset(request.get("frame"), float(now_s))
            elif op == "audit":
                response = {"status": "ok", "entries": gateway.audit, "audit_hash": gateway.previous_audit_hash, "latched": gateway.latched}
            else:
                raise ProtocolFault("unsupported_operation")
            respond(response)
        except (ProtocolFault, TypeError, ValueError, KeyError, OverflowError) as exc:
            if gateway is not None:
                gateway._latch([str(exc) or type(exc).__name__])
                gateway.latch_audit_hash = gateway._audit_event({"event": "request_refused", "hazards": [str(exc) or type(exc).__name__]})
            respond({
                "status": "refused", "hazards": [str(exc) or type(exc).__name__],
                "latched": gateway.latched if gateway else True,
                "protective_stop_request": True, "command_family": "hold",
                "joint_effort": list(config.get("action_envelope", {}).get("hold_effort", [])),
                "virtual_dispatch_authorized": False,
                "physical_execution_authorized": False,
            })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
