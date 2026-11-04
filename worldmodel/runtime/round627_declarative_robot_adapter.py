#!/usr/bin/env python3
"""Configuration-only vendor telemetry/action adapter for Round 627."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Mapping[str, Any], excluded: tuple[str, ...] = ()) -> str:
    return hashlib.sha256(canonical({key: item for key, item in value.items() if key not in excluded})).hexdigest()


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def configuration_identity(config: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical(config)).hexdigest()


class Adapter:
    def __init__(self, protocol: Mapping[str, Any], vendor_key: str, session_id: str) -> None:
        require(vendor_key in protocol["vendors"] and bool(session_id), "adapter initialization")
        self.protocol = protocol
        self.vendor_key = vendor_key
        self.config = protocol["vendors"][vendor_key]
        self.config_identity = configuration_identity(self.config)
        self.session_id = session_id
        self.last_telemetry_sequence = -1
        self.last_command_sequence = -1
        canonical_names = protocol["canonical"]["joint_names"]
        vendor_names = self.config["telemetry_joint_order"]
        require(len(vendor_names) == len(canonical_names) and set(vendor_names) == set(canonical_names), "joint mapping bijection")
        require(len(set(vendor_names)) == len(vendor_names), "duplicate joint mapping")

    def validate_envelope(self, frame: Any, schema: str, expected_sequence: int) -> None:
        fields = {"schema", "protocol_identity", "vendor_id", "configuration_identity", "sequence",
                  "payload", "payload_digest", "physical_execution_authorized"}
        require(isinstance(frame, dict) and set(frame) == fields, "envelope fields")
        require(frame["schema"] == schema and frame["protocol_identity"] == self.protocol["protocol_identity"], "envelope schema")
        require(frame["vendor_id"] == self.config["vendor_id"] and frame["configuration_identity"] == self.config_identity, "vendor configuration identity")
        require(frame["physical_execution_authorized"] is False, "vendor authority")
        require(isinstance(frame["sequence"], int) and not isinstance(frame["sequence"], bool) and frame["sequence"] == expected_sequence, "sequence continuity")
        require(frame["payload_digest"] == digest(frame, ("payload_digest",)), "payload digest")

    def telemetry(self, frame: Any, now_s: Any) -> dict[str, Any]:
        self.validate_envelope(frame, "worldmodel.vendor-telemetry.v1", self.last_telemetry_sequence + 1)
        require(finite(now_s), "now time")
        payload = frame["payload"]
        fields = {"frame_id", "timestamp_raw", "joint_names", "position_raw", "velocity_raw", "effort_raw"}
        require(isinstance(payload, dict) and set(payload) == fields, "telemetry fields")
        require(payload["frame_id"] == self.config["frame_id"] and payload["joint_names"] == self.config["telemetry_joint_order"], "telemetry frame/order")
        count = len(self.config["telemetry_joint_order"])
        for key in ("position_raw", "velocity_raw", "effort_raw"):
            require(isinstance(payload[key], list) and len(payload[key]) == count and all(finite(value) for value in payload[key]), f"telemetry {key}")
        require(finite(payload["timestamp_raw"]), "telemetry timestamp")
        timestamp = (float(payload["timestamp_raw"]) - float(self.config["timestamp_zero_raw"])) * float(self.config["timestamp_scale_to_s"])
        age = float(now_s) - timestamp
        require(age >= -float(self.protocol["timing"]["maximum_future_lead_s"]), "future telemetry")
        require(age <= float(self.protocol["timing"]["maximum_age_s"]), "stale telemetry")
        by_name: dict[str, tuple[float, float, float]] = {}
        for index, name in enumerate(self.config["telemetry_joint_order"]):
            sign = float(self.config["axis_sign"][index])
            position = sign * (float(payload["position_raw"][index]) - float(self.config["position_zero_raw"][index])) * float(self.config["position_scale_to_rad"][index])
            velocity = sign * float(payload["velocity_raw"][index]) * float(self.config["velocity_scale_to_rad_s"][index])
            effort = sign * float(payload["effort_raw"][index]) * float(self.config["effort_scale_to_nm"][index])
            by_name[name] = (position, velocity, effort)
        names = self.protocol["canonical"]["joint_names"]
        position = [by_name[name][0] for name in names]
        velocity = [by_name[name][1] for name in names]
        effort = [by_name[name][2] for name in names]
        limits = self.protocol["canonical"]
        require(all(abs(value) <= float(limit) for value, limit in zip(position, limits["position_abs_max"])), "canonical position limit")
        require(all(abs(value) <= float(limit) for value, limit in zip(velocity, limits["velocity_abs_max"])), "canonical velocity limit")
        require(all(abs(value) <= float(limit) for value, limit in zip(effort, limits["effort_abs_max"])), "canonical effort limit")
        state = {
            "schema": "worldmodel.canonical-robot-state.v1", "protocol_identity": self.protocol["protocol_identity"],
            "session_id": self.session_id, "embodiment_id": limits["embodiment_id"],
            "sequence": frame["sequence"], "timestamp_s": timestamp, "joint_names": names,
            "joint_position_rad": position, "joint_velocity_rad_s": velocity,
            "joint_effort_nm": effort, "source_vendor_id": self.config["vendor_id"],
            "source_configuration_identity": self.config_identity,
            "source_payload_digest": frame["payload_digest"], "adapter_execution_authorized": False,
            "physical_execution_authorized": False,
        }
        sealed = {**state, "state_identity": digest(state)}
        self.last_telemetry_sequence = frame["sequence"]
        return {"status": "state", "state": sealed, "physical_execution_authorized": False}

    def command(self, request: Any) -> dict[str, Any]:
        fields = {"sequence", "canonical_effort_nm", "gateway_decision_id", "gateway_audit_hash",
                  "gateway_virtual_dispatch_authorized", "gateway_physical_execution_authorized"}
        require(isinstance(request, dict) and set(request) == fields, "command request fields")
        sequence = request["sequence"]
        require(isinstance(sequence, int) and not isinstance(sequence, bool) and sequence == self.last_command_sequence + 1, "command sequence")
        effort = request["canonical_effort_nm"]
        count = len(self.protocol["canonical"]["joint_names"])
        require(isinstance(effort, list) and len(effort) == count and all(finite(value) for value in effort), "canonical command")
        require(all(abs(float(value)) <= float(limit) for value, limit in zip(effort, self.protocol["canonical"]["effort_abs_max"])), "canonical command limit")
        require(isinstance(request["gateway_decision_id"], str) and request["gateway_decision_id"], "gateway decision")
        require(isinstance(request["gateway_audit_hash"], str) and len(request["gateway_audit_hash"]) == 64, "gateway audit")
        require(request["gateway_virtual_dispatch_authorized"] is True and request["gateway_physical_execution_authorized"] is False, "gateway authority")
        canonical_by_name = dict(zip(self.protocol["canonical"]["joint_names"], (float(value) for value in effort)))
        raw = [canonical_by_name[name] * float(self.config["command_scale_from_nm"][index])
               for index, name in enumerate(self.config["telemetry_joint_order"])]
        payload = {
            "frame_id": self.config["frame_id"], "joint_names": self.config["telemetry_joint_order"],
            "command_family": "joint_effort", "effort_command_raw": raw,
            "gateway_decision_id": request["gateway_decision_id"], "gateway_audit_hash": request["gateway_audit_hash"],
        }
        envelope = {
            "schema": "worldmodel.vendor-command.v1", "protocol_identity": self.protocol["protocol_identity"],
            "vendor_id": self.config["vendor_id"], "configuration_identity": self.config_identity,
            "sequence": sequence, "payload": payload, "physical_execution_authorized": False,
        }
        sealed = {**envelope, "payload_digest": digest(envelope)}
        self.last_command_sequence = sequence
        return {"status": "command", "command": sealed, "physical_execution_authorized": False}

    def decode_command(self, frame: Any) -> list[float]:
        self.validate_envelope(frame, "worldmodel.vendor-command.v1", frame.get("sequence") if isinstance(frame, dict) else -1)
        payload = frame["payload"]
        expected = {"frame_id", "joint_names", "command_family", "effort_command_raw", "gateway_decision_id", "gateway_audit_hash"}
        require(isinstance(payload, dict) and set(payload) == expected, "vendor command fields")
        require(payload["frame_id"] == self.config["frame_id"] and payload["joint_names"] == self.config["telemetry_joint_order"] and payload["command_family"] == "joint_effort", "vendor command layout")
        raw = payload["effort_command_raw"]
        require(isinstance(raw, list) and len(raw) == len(self.config["telemetry_joint_order"]) and all(finite(value) for value in raw), "vendor command values")
        by_name = {name: float(raw[index]) / float(self.config["command_scale_from_nm"][index])
                   for index, name in enumerate(self.config["telemetry_joint_order"])}
        return [by_name[name] for name in self.protocol["canonical"]["joint_names"]]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--vendor", required=True)
    args = parser.parse_args()
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        require(protocol.get("schema") == "worldmodel.declarative-company-robot-adapter.v1", "protocol schema")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    adapter: Adapter | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > int(protocol["timing"]["maximum_output_bytes"]):
                raise ValueError("oversized request")
            request = json.loads(raw)
            require(isinstance(request, dict), "request schema")
            if request.get("op") == "initialize":
                require(adapter is None and set(request) == {"op", "protocol_identity", "session_id"}, "initialize schema")
                require(request["protocol_identity"] == protocol["protocol_identity"], "initialize identity")
                adapter = Adapter(protocol, args.vendor, str(request["session_id"]))
                respond({"status": "ready", "configuration_identity": adapter.config_identity, "physical_execution_authorized": False})
            elif request.get("op") == "telemetry":
                require(adapter is not None and set(request) == {"op", "frame", "now_s"}, "telemetry request")
                respond(adapter.telemetry(request["frame"], request["now_s"]))
            elif request.get("op") == "command":
                require(adapter is not None and set(request) == {"op", "request"}, "command request")
                respond(adapter.command(request["request"]))
            elif request.get("op") == "shutdown":
                require(adapter is not None and set(request) == {"op"}, "shutdown schema")
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
            respond({"status": "refused", "error": str(error), "state_advanced": False,
                     "physical_execution_authorized": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
