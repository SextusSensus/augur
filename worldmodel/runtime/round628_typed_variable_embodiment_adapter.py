#!/usr/bin/env python3
"""Manifest-bound variable-dimension telemetry and typed-action adapter."""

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


class Adapter:
    def __init__(self, manifest: Mapping[str, Any], selection: Mapping[str, Any], vendor_key: str) -> None:
        require(manifest.get("manifest_identity") == selection.get("manifest_identity"), "adapter manifest selection")
        require(selection.get("schema") == "worldmodel.capability-selection.v1" and selection.get("physical_execution_authorized") is False, "adapter selection")
        embodiment_id = selection["embodiment_id"]
        require(embodiment_id in manifest["embodiments"], "adapter embodiment")
        self.manifest = manifest
        self.selection = selection
        self.embodiment = manifest["embodiments"][embodiment_id]
        require(selection["embodiment_identity"] == self.embodiment["embodiment_identity"], "adapter embodiment identity")
        require(vendor_key in self.embodiment["vendors"], "adapter vendor")
        self.vendor_key = vendor_key
        self.vendor = self.embodiment["vendors"][vendor_key]
        self.capabilities = {item["family"]: item for item in selection["selected_capabilities"]}
        require(set(self.capabilities) == set(selection["selected_families"]), "adapter selected capabilities")
        self.channel_by_name = {item["name"]: item for item in self.embodiment["channels"]}
        self.last_telemetry_sequence = -1
        self.last_command_sequence = -1

    def _envelope(self, frame: Any, schema: str, expected_sequence: int) -> Mapping[str, Any]:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_identity", "selection_identity", "vendor_id", "configuration_identity", "sequence", "payload", "payload_digest", "physical_execution_authorized"}
        require(isinstance(frame, dict) and set(frame) == fields, "adapter envelope fields")
        require(frame["schema"] == schema and frame["protocol_identity"] == self.manifest["protocol_identity"], "adapter envelope schema")
        require(frame["manifest_identity"] == self.manifest["manifest_identity"] and frame["embodiment_identity"] == self.embodiment["embodiment_identity"] and frame["selection_identity"] == self.selection["selection_identity"], "adapter lifecycle identity")
        require(frame["vendor_id"] == self.vendor["vendor_id"] and frame["configuration_identity"] == self.vendor["configuration_identity"], "adapter vendor identity")
        require(frame["physical_execution_authorized"] is False, "adapter physical authority")
        require(isinstance(frame["sequence"], int) and not isinstance(frame["sequence"], bool) and frame["sequence"] == expected_sequence, "adapter sequence")
        require(frame["payload_digest"] == identity({key: value for key, value in frame.items() if key != "payload_digest"}), "adapter payload digest")
        return frame

    def telemetry(self, frame: Any, now_s: Any) -> dict[str, Any]:
        self._envelope(frame, "worldmodel.variable-vendor-telemetry.v1", self.last_telemetry_sequence + 1)
        require(finite(now_s), "adapter now")
        payload = frame["payload"]
        fields = {"frame_id", "timestamp_raw", "channel_names", "position_raw", "velocity_raw", "effort_raw"}
        require(isinstance(payload, dict) and set(payload) == fields, "adapter telemetry fields")
        order = self.vendor["channel_order"]
        require(payload["frame_id"] == self.vendor["frame_id"] and payload["channel_names"] == order, "adapter telemetry layout")
        for field in ("position_raw", "velocity_raw", "effort_raw"):
            require(isinstance(payload[field], list) and len(payload[field]) == len(order) and all(finite(value) for value in payload[field]), f"adapter {field}")
        require(finite(payload["timestamp_raw"]), "adapter timestamp")
        timestamp = (float(payload["timestamp_raw"]) - float(self.vendor["timestamp_zero_raw"])) * float(self.vendor["timestamp_scale_to_s"])
        age = float(now_s) - timestamp
        require(age >= -float(self.manifest["timing"]["maximum_future_lead_s"]), "adapter future telemetry")
        require(age <= float(self.manifest["timing"]["maximum_age_s"]), "adapter stale telemetry")
        by_name: dict[str, tuple[float, float, float]] = {}
        for index, name in enumerate(order):
            sign = float(self.vendor["axis_sign"][index])
            position = sign * (float(payload["position_raw"][index]) - float(self.vendor["position_zero_raw"][index])) * float(self.vendor["position_scale_to_si"][index])
            velocity = sign * float(payload["velocity_raw"][index]) * float(self.vendor["velocity_scale_to_si"][index])
            effort = sign * float(payload["effort_raw"][index]) * float(self.vendor["effort_scale_to_si"][index])
            channel = self.channel_by_name[name]
            require(abs(position) <= float(channel["position_abs_max"]) and abs(velocity) <= float(channel["velocity_abs_max"]) and abs(effort) <= float(channel["effort_abs_max"]), f"adapter channel bound:{name}")
            by_name[name] = (position, velocity, effort)
        canonical_order = self.embodiment["canonical_channel_order"]
        core = {
            "schema": "worldmodel.variable-canonical-robot-state.v1",
            "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"],
            "embodiment_id": self.selection["embodiment_id"],
            "embodiment_identity": self.embodiment["embodiment_identity"],
            "selection_identity": self.selection["selection_identity"],
            "session_id": self.selection["session_id"],
            "sequence": frame["sequence"], "timestamp_s": timestamp,
            "channel_names": list(canonical_order),
            "channel_kinds": [self.channel_by_name[name]["kind"] for name in canonical_order],
            "position_si": [by_name[name][0] for name in canonical_order],
            "velocity_si": [by_name[name][1] for name in canonical_order],
            "effort_si": [by_name[name][2] for name in canonical_order],
            "source_vendor_id": self.vendor["vendor_id"],
            "source_configuration_identity": self.vendor["configuration_identity"],
            "source_payload_digest": frame["payload_digest"],
            "physical_execution_authorized": False,
        }
        state = {**core, "state_identity": identity(core)}
        self.last_telemetry_sequence = frame["sequence"]
        return state

    def command(self, request: Any, now_s: Any) -> dict[str, Any]:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_identity", "selection_identity", "session_id", "sequence", "family", "channels", "unit", "values", "gateway_decision_id", "gateway_audit_hash", "gateway_virtual_dispatch_authorized", "gateway_physical_execution_authorized"}
        require(isinstance(request, dict) and set(request) == fields, "adapter command fields")
        require(request["schema"] == "worldmodel.typed-canonical-action.v1" and request["protocol_identity"] == self.manifest["protocol_identity"], "adapter command schema")
        require(request["manifest_identity"] == self.manifest["manifest_identity"] and request["embodiment_identity"] == self.embodiment["embodiment_identity"] and request["selection_identity"] == self.selection["selection_identity"] and request["session_id"] == self.selection["session_id"], "adapter command lifecycle")
        require(finite(now_s) and float(now_s) <= float(self.selection["expires_at_s"]), "adapter selection expired")
        require(isinstance(request["sequence"], int) and not isinstance(request["sequence"], bool) and request["sequence"] == self.last_command_sequence + 1, "adapter command sequence")
        family = request["family"]
        require(family in self.capabilities, "adapter unsupported family")
        capability = self.capabilities[family]
        require(request["channels"] == capability["channels"] and request["unit"] == capability["unit"], "adapter command semantics")
        values = request["values"]
        require(isinstance(values, list) and len(values) == capability["dimension"] and all(finite(value) for value in values), "adapter command values")
        require(all(abs(float(value)) <= float(bound) for value, bound in zip(values, capability["absolute_bounds"])), "adapter command bounds")
        require(isinstance(request["gateway_decision_id"], str) and request["gateway_decision_id"], "adapter gateway decision")
        require(isinstance(request["gateway_audit_hash"], str) and len(request["gateway_audit_hash"]) == 64, "adapter gateway audit")
        require(request["gateway_virtual_dispatch_authorized"] is True and request["gateway_physical_execution_authorized"] is False, "adapter gateway authority")
        value_by_name = dict(zip(capability["channels"], (float(value) for value in values)))
        vendor_channels = [name for name in self.vendor["channel_order"] if name in value_by_name]
        quantity = "position" if family in {"joint_position", "gripper_position"} else "velocity" if family in {"joint_velocity", "wheel_velocity"} else "effort"
        raw_values: list[float] = []
        for name in vendor_channels:
            index = self.vendor["channel_order"].index(name)
            raw = value_by_name[name] / float(self.vendor["axis_sign"][index]) / float(self.vendor[f"{quantity}_scale_to_si"][index])
            if quantity == "position":
                raw += float(self.vendor["position_zero_raw"][index])
            raw_values.append(raw)
        payload = {"frame_id": self.vendor["frame_id"], "family": family, "unit": capability["unit"], "channel_names": vendor_channels, "values_raw": raw_values, "gateway_decision_id": request["gateway_decision_id"], "gateway_audit_hash": request["gateway_audit_hash"]}
        envelope = {
            "schema": "worldmodel.variable-vendor-command.v1", "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"], "embodiment_identity": self.embodiment["embodiment_identity"],
            "selection_identity": self.selection["selection_identity"], "vendor_id": self.vendor["vendor_id"],
            "configuration_identity": self.vendor["configuration_identity"], "sequence": request["sequence"],
            "payload": payload, "physical_execution_authorized": False,
        }
        command = {**envelope, "payload_digest": identity(envelope)}
        self.last_command_sequence = request["sequence"]
        return command

    def decode_command(self, frame: Any) -> dict[str, Any]:
        self._envelope(frame, "worldmodel.variable-vendor-command.v1", frame.get("sequence") if isinstance(frame, dict) else -1)
        payload = frame["payload"]
        require(isinstance(payload, dict) and set(payload) == {"frame_id", "family", "unit", "channel_names", "values_raw", "gateway_decision_id", "gateway_audit_hash"}, "adapter vendor command fields")
        family = payload["family"]
        require(family in self.capabilities, "adapter vendor unsupported family")
        capability = self.capabilities[family]
        expected_channels = [name for name in self.vendor["channel_order"] if name in capability["channels"]]
        require(payload["frame_id"] == self.vendor["frame_id"] and payload["unit"] == capability["unit"] and payload["channel_names"] == expected_channels, "adapter vendor command semantics")
        require(isinstance(payload["values_raw"], list) and len(payload["values_raw"]) == len(expected_channels) and all(finite(value) for value in payload["values_raw"]), "adapter vendor command values")
        quantity = "position" if family in {"joint_position", "gripper_position"} else "velocity" if family in {"joint_velocity", "wheel_velocity"} else "effort"
        by_name: dict[str, float] = {}
        for raw, name in zip(payload["values_raw"], expected_channels):
            index = self.vendor["channel_order"].index(name)
            adjusted = float(raw) - float(self.vendor["position_zero_raw"][index]) if quantity == "position" else float(raw)
            by_name[name] = adjusted * float(self.vendor["axis_sign"][index]) * float(self.vendor[f"{quantity}_scale_to_si"][index])
        return {"family": family, "channels": capability["channels"], "unit": capability["unit"], "values": [by_name[name] for name in capability["channels"]]}


__all__ = ["Adapter", "canonical", "identity"]
