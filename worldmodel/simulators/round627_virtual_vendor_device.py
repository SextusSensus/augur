#!/usr/bin/env python3
"""Independent configuration-driven virtual vendor device for Round 627."""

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


def config_identity(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def truth(time_s: float) -> dict[str, list[float]]:
    return {
        "position": [0.4 * math.sin(0.5 * time_s), -0.3 * math.cos(0.4 * time_s)],
        "velocity": [0.2 * math.cos(0.5 * time_s), 0.12 * math.sin(0.4 * time_s)],
        "effort": [0.2 * math.cos(0.3 * time_s), -0.1 * math.sin(0.2 * time_s)],
    }


class Device:
    def __init__(self, protocol: Mapping[str, Any], vendor_key: str, session_id: str) -> None:
        require(vendor_key in protocol["vendors"] and bool(session_id), "device initialization")
        self.protocol = protocol
        self.config = protocol["vendors"][vendor_key]
        self.config_identity = config_identity(self.config)
        self.session_id = session_id
        self.sequence = 0
        self.last_command_sequence = -1

    def telemetry(self) -> dict[str, Any]:
        count = int(self.protocol["canonical"]["samples"])
        if self.sequence >= count:
            return {"status": "eof", "physical_execution_authorized": False}
        time_s = self.sequence * float(self.protocol["canonical"]["sample_period_s"])
        physical = truth(time_s)
        canonical_names = self.protocol["canonical"]["joint_names"]
        indexed = {name: index for index, name in enumerate(canonical_names)}
        position_raw: list[float] = []
        velocity_raw: list[float] = []
        effort_raw: list[float] = []
        for vendor_index, name in enumerate(self.config["telemetry_joint_order"]):
            canonical_index = indexed[name]
            sign = float(self.config["axis_sign"][vendor_index])
            position_raw.append(physical["position"][canonical_index] / sign /
                                float(self.config["position_scale_to_rad"][vendor_index]) +
                                float(self.config["position_zero_raw"][vendor_index]))
            velocity_raw.append(physical["velocity"][canonical_index] / sign /
                                float(self.config["velocity_scale_to_rad_s"][vendor_index]))
            effort_raw.append(physical["effort"][canonical_index] / sign /
                              float(self.config["effort_scale_to_nm"][vendor_index]))
        payload = {
            "frame_id": self.config["frame_id"],
            "timestamp_raw": time_s / float(self.config["timestamp_scale_to_s"]) +
                             float(self.config["timestamp_zero_raw"]),
            "joint_names": self.config["telemetry_joint_order"],
            "position_raw": position_raw, "velocity_raw": velocity_raw,
            "effort_raw": effort_raw,
        }
        envelope = {
            "schema": "worldmodel.vendor-telemetry.v1",
            "protocol_identity": self.protocol["protocol_identity"],
            "vendor_id": self.config["vendor_id"],
            "configuration_identity": self.config_identity,
            "sequence": self.sequence, "payload": payload,
            "physical_execution_authorized": False,
        }
        sealed = {**envelope, "payload_digest": digest(envelope)}
        self.sequence += 1
        return {"status": "telemetry", "frame": sealed, "physical_execution_authorized": False}

    def apply(self, frame: Any) -> dict[str, Any]:
        fields = {"schema", "protocol_identity", "vendor_id", "configuration_identity", "sequence",
                  "payload", "payload_digest", "physical_execution_authorized"}
        require(isinstance(frame, dict) and set(frame) == fields, "command envelope")
        require(frame["schema"] == "worldmodel.vendor-command.v1" and
                frame["protocol_identity"] == self.protocol["protocol_identity"], "command schema")
        require(frame["vendor_id"] == self.config["vendor_id"] and
                frame["configuration_identity"] == self.config_identity, "command configuration")
        require(frame["payload_digest"] == digest(frame, ("payload_digest",)), "command digest")
        require(frame["physical_execution_authorized"] is False, "command physical authority")
        require(frame["sequence"] == self.last_command_sequence + 1, "command sequence")
        payload = frame["payload"]
        require(payload["joint_names"] == self.config["telemetry_joint_order"] and
                payload["frame_id"] == self.config["frame_id"] and
                payload["command_family"] == "joint_effort", "command layout")
        raw = payload["effort_command_raw"]
        require(isinstance(raw, list) and len(raw) == len(self.config["telemetry_joint_order"]) and
                all(finite(value) for value in raw), "command values")
        decoded_by_name = {
            name: float(raw[index]) / float(self.config["command_scale_from_nm"][index])
            for index, name in enumerate(self.config["telemetry_joint_order"])
        }
        canonical_effort = [decoded_by_name[name] for name in self.protocol["canonical"]["joint_names"]]
        require(all(abs(value) <= float(limit) for value, limit in
                    zip(canonical_effort, self.protocol["canonical"]["effort_abs_max"])), "command physical limit")
        self.last_command_sequence = frame["sequence"]
        outcome = {
            "schema": "worldmodel.virtual-vendor-command-outcome.v1",
            "protocol_identity": self.protocol["protocol_identity"],
            "vendor_id": self.config["vendor_id"], "sequence": frame["sequence"],
            "command_payload_digest": frame["payload_digest"],
            "canonical_effort_nm": canonical_effort, "accepted": True,
            "physical_execution_authorized": False,
        }
        return {"status": "accepted", "outcome": {**outcome, "outcome_identity": digest(outcome)},
                "physical_execution_authorized": False}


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
    device: Device | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > int(protocol["timing"]["maximum_output_bytes"]):
                raise ValueError("oversized request")
            request = json.loads(raw)
            require(isinstance(request, dict), "request schema")
            if request.get("op") == "initialize":
                require(device is None and set(request) == {"op", "protocol_identity", "session_id"}, "initialize schema")
                require(request["protocol_identity"] == protocol["protocol_identity"], "initialize identity")
                device = Device(protocol, args.vendor, str(request["session_id"]))
                respond({"status": "ready", "configuration_identity": device.config_identity,
                         "physical_execution_authorized": False})
            elif request.get("op") == "next":
                require(device is not None and set(request) == {"op"}, "next schema")
                respond(device.telemetry())
            elif request.get("op") == "apply":
                require(device is not None and set(request) == {"op", "command"}, "apply schema")
                respond(device.apply(request["command"]))
            elif request.get("op") == "shutdown":
                require(device is not None and set(request) == {"op"}, "shutdown schema")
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
