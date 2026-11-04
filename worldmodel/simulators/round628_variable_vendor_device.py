#!/usr/bin/env python3
"""Independent manifest-driven virtual device for Round 628."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Mapping


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def identity(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


class Device:
    def __init__(self, manifest: Mapping[str, Any], selection: Mapping[str, Any], vendor_key: str) -> None:
        embodiment_id = selection.get("embodiment_id")
        require(manifest.get("manifest_identity") == selection.get("manifest_identity") and embodiment_id in manifest["embodiments"], "device lifecycle")
        self.manifest = manifest
        self.selection = selection
        self.embodiment = manifest["embodiments"][embodiment_id]
        require(selection.get("embodiment_identity") == self.embodiment["embodiment_identity"] and selection.get("physical_execution_authorized") is False, "device embodiment")
        require(vendor_key in self.embodiment["vendors"], "device vendor")
        self.vendor = self.embodiment["vendors"][vendor_key]
        self.channel_by_name = {item["name"]: item for item in self.embodiment["channels"]}
        self.capabilities = {item["family"]: item for item in selection["selected_capabilities"]}
        self.sequence = 0
        self.last_command_sequence = -1

    def truth(self, time_s: float) -> dict[str, dict[str, float]]:
        result: dict[str, dict[str, float]] = {}
        stable_index = {name: index for index, name in enumerate(sorted(item["name"] for item in self.embodiment["channels"]))}
        for channel in self.embodiment["channels"]:
            index = stable_index[channel["name"]]
            frequency = 0.15 + 0.025 * index
            amplitude = min(0.2 + 0.01 * index, 0.25 * float(channel["position_abs_max"]))
            if channel["kind"] == "continuous":
                amplitude = 0.4
            position = amplitude * math.sin(frequency * time_s + 0.1 * index)
            velocity = amplitude * frequency * math.cos(frequency * time_s + 0.1 * index)
            effort = min(0.1 * float(channel["effort_abs_max"]), 0.2 + 0.05 * index) * math.sin(0.2 * time_s + 0.07 * index)
            result[channel["name"]] = {"position": position, "velocity": velocity, "effort": effort}
        return result

    def telemetry(self) -> dict[str, Any]:
        time_s = self.sequence * 0.02
        truth = self.truth(time_s)
        position_raw: list[float] = []
        velocity_raw: list[float] = []
        effort_raw: list[float] = []
        for index, name in enumerate(self.vendor["channel_order"]):
            sign = float(self.vendor["axis_sign"][index])
            position_raw.append(truth[name]["position"] / sign / float(self.vendor["position_scale_to_si"][index]) + float(self.vendor["position_zero_raw"][index]))
            velocity_raw.append(truth[name]["velocity"] / sign / float(self.vendor["velocity_scale_to_si"][index]))
            effort_raw.append(truth[name]["effort"] / sign / float(self.vendor["effort_scale_to_si"][index]))
        payload = {"frame_id": self.vendor["frame_id"], "timestamp_raw": time_s / float(self.vendor["timestamp_scale_to_s"]) + float(self.vendor["timestamp_zero_raw"]), "channel_names": list(self.vendor["channel_order"]), "position_raw": position_raw, "velocity_raw": velocity_raw, "effort_raw": effort_raw}
        envelope = {
            "schema": "worldmodel.variable-vendor-telemetry.v1", "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"], "embodiment_identity": self.embodiment["embodiment_identity"],
            "selection_identity": self.selection["selection_identity"], "vendor_id": self.vendor["vendor_id"],
            "configuration_identity": self.vendor["configuration_identity"], "sequence": self.sequence,
            "payload": payload, "physical_execution_authorized": False,
        }
        self.sequence += 1
        return {**envelope, "payload_digest": identity(envelope)}

    def apply(self, frame: Any) -> dict[str, Any]:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_identity", "selection_identity", "vendor_id", "configuration_identity", "sequence", "payload", "physical_execution_authorized", "payload_digest"}
        require(isinstance(frame, dict) and set(frame) == fields, "device command envelope")
        require(frame["schema"] == "worldmodel.variable-vendor-command.v1" and frame["protocol_identity"] == self.manifest["protocol_identity"], "device command schema")
        require(frame["manifest_identity"] == self.manifest["manifest_identity"] and frame["embodiment_identity"] == self.embodiment["embodiment_identity"] and frame["selection_identity"] == self.selection["selection_identity"], "device command lifecycle")
        require(frame["vendor_id"] == self.vendor["vendor_id"] and frame["configuration_identity"] == self.vendor["configuration_identity"], "device command vendor")
        require(frame["physical_execution_authorized"] is False and frame["payload_digest"] == identity({key: value for key, value in frame.items() if key != "payload_digest"}), "device command integrity")
        require(frame["sequence"] == self.last_command_sequence + 1, "device command sequence")
        payload = frame["payload"]
        require(isinstance(payload, dict) and set(payload) == {"frame_id", "family", "unit", "channel_names", "values_raw", "gateway_decision_id", "gateway_audit_hash"}, "device command fields")
        family = payload["family"]
        require(family in self.capabilities, "device unsupported family")
        capability = self.capabilities[family]
        expected_channels = [name for name in self.vendor["channel_order"] if name in capability["channels"]]
        require(payload["frame_id"] == self.vendor["frame_id"] and payload["unit"] == capability["unit"] and payload["channel_names"] == expected_channels, "device command semantics")
        require(isinstance(payload["values_raw"], list) and len(payload["values_raw"]) == len(expected_channels) and all(finite(value) for value in payload["values_raw"]), "device command values")
        quantity = "position" if family in {"joint_position", "gripper_position"} else "velocity" if family in {"joint_velocity", "wheel_velocity"} else "effort"
        by_name: dict[str, float] = {}
        for raw, name in zip(payload["values_raw"], expected_channels):
            index = self.vendor["channel_order"].index(name)
            adjusted = float(raw) - float(self.vendor["position_zero_raw"][index]) if quantity == "position" else float(raw)
            by_name[name] = adjusted * float(self.vendor["axis_sign"][index]) * float(self.vendor[f"{quantity}_scale_to_si"][index])
        values = [by_name[name] for name in capability["channels"]]
        require(all(abs(value) <= float(bound) for value, bound in zip(values, capability["absolute_bounds"])), "device command bounds")
        self.last_command_sequence = frame["sequence"]
        core = {"schema": "worldmodel.variable-virtual-outcome.v1", "protocol_identity": self.manifest["protocol_identity"], "manifest_identity": self.manifest["manifest_identity"], "embodiment_identity": self.embodiment["embodiment_identity"], "selection_identity": self.selection["selection_identity"], "vendor_id": self.vendor["vendor_id"], "sequence": frame["sequence"], "family": family, "channels": capability["channels"], "unit": capability["unit"], "realized_values": values, "command_payload_digest": frame["payload_digest"], "physical_execution_authorized": False}
        return {**core, "outcome_identity": identity(core)}


__all__ = ["Device", "canonical", "identity"]
