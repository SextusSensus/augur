#!/usr/bin/env python3
"""Deterministic fail-closed compiler for Round 628 embodiment manifests."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping


POSITION_UNITS = {"rad", "m"}
VELOCITY_UNITS = {"rad/s", "m/s"}
EFFORT_UNITS = {"N*m", "N"}
KINDS = {"revolute", "continuous", "prismatic"}
FAMILY_UNIT_FIELD = {
    "joint_position": "position_unit",
    "joint_velocity": "velocity_unit",
    "joint_effort": "effort_unit",
    "wheel_velocity": "velocity_unit",
    "gripper_position": "position_unit",
}
FAMILY_BOUND_FIELD = {
    "joint_position": "position_abs_max",
    "joint_velocity": "velocity_abs_max",
    "joint_effort": "effort_abs_max",
    "wheel_velocity": "velocity_abs_max",
    "gripper_position": "position_abs_max",
}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def identity(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite_positive(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) and float(value) > 0.0


def exact_fields(value: Any, fields: set[str], label: str) -> Mapping[str, Any]:
    require(isinstance(value, dict) and set(value) == fields, f"{label} fields")
    return value


def compile_embodiment(name: str, source: Any) -> dict[str, Any]:
    exact_fields(source, {"root_frame", "frames", "channels", "action_capabilities", "vendors"}, f"embodiment {name}")
    require(isinstance(name, str) and name and isinstance(source["root_frame"], str), "embodiment identity")

    frames = source["frames"]
    require(isinstance(frames, list) and frames, "frames")
    frame_by_name: dict[str, Mapping[str, Any]] = {}
    for item in frames:
        frame = exact_fields(item, {"name", "parent"}, "frame")
        require(isinstance(frame["name"], str) and frame["name"] not in frame_by_name, "duplicate frame")
        require(frame["parent"] is None or isinstance(frame["parent"], str), "frame parent")
        frame_by_name[frame["name"]] = frame
    require(source["root_frame"] in frame_by_name and frame_by_name[source["root_frame"]]["parent"] is None, "root frame")
    require(sum(frame["parent"] is None for frame in frames) == 1, "single frame root")
    for frame in frames:
        if frame["parent"] is not None:
            require(frame["parent"] in frame_by_name, "disconnected frame")
        visited: set[str] = set()
        cursor: str | None = frame["name"]
        while cursor is not None:
            require(cursor not in visited, "frame cycle")
            visited.add(cursor)
            cursor = frame_by_name[cursor]["parent"]
        require(source["root_frame"] in visited, "frame not connected to root")

    channels = source["channels"]
    require(isinstance(channels, list) and channels, "channels")
    channel_fields = {"name", "kind", "frame", "position_unit", "position_abs_max", "velocity_unit", "velocity_abs_max", "effort_unit", "effort_abs_max"}
    channel_by_name: dict[str, Mapping[str, Any]] = {}
    for item in channels:
        channel = exact_fields(item, channel_fields, "channel")
        cname = channel["name"]
        require(isinstance(cname, str) and cname and cname not in channel_by_name, "duplicate channel")
        require(channel["kind"] in KINDS and channel["frame"] in frame_by_name, "channel kind/frame")
        require(channel["position_unit"] in POSITION_UNITS and channel["velocity_unit"] in VELOCITY_UNITS and channel["effort_unit"] in EFFORT_UNITS, "channel unit")
        if channel["kind"] in {"revolute", "continuous"}:
            require((channel["position_unit"], channel["velocity_unit"], channel["effort_unit"]) == ("rad", "rad/s", "N*m"), "rotary channel dimensions")
        else:
            require((channel["position_unit"], channel["velocity_unit"], channel["effort_unit"]) == ("m", "m/s", "N"), "linear channel dimensions")
        require(all(finite_positive(channel[field]) for field in ("position_abs_max", "velocity_abs_max", "effort_abs_max")), "channel bounds")
        channel_by_name[cname] = channel

    capabilities = source["action_capabilities"]
    require(isinstance(capabilities, list) and capabilities, "capabilities")
    compiled_capabilities: list[dict[str, Any]] = []
    families: set[str] = set()
    for item in capabilities:
        capability = exact_fields(item, {"family", "channels", "unit"}, "capability")
        family = capability["family"]
        names = capability["channels"]
        require(family in FAMILY_UNIT_FIELD and family not in families, "capability family")
        require(isinstance(names, list) and names and len(names) == len(set(names)) and all(channel in channel_by_name for channel in names), "capability channels")
        unit_field = FAMILY_UNIT_FIELD[family]
        require(all(channel_by_name[channel][unit_field] == capability["unit"] for channel in names), "capability unit")
        if family == "wheel_velocity":
            require(all(channel_by_name[channel]["kind"] == "continuous" for channel in names), "wheel capability kind")
        if family == "gripper_position":
            require(all(channel_by_name[channel]["kind"] == "prismatic" for channel in names), "gripper capability kind")
        bounds = [float(channel_by_name[channel][FAMILY_BOUND_FIELD[family]]) for channel in names]
        compiled_capabilities.append({"family": family, "channels": list(names), "unit": capability["unit"], "absolute_bounds": bounds, "dimension": len(names)})
        families.add(family)

    vendors = source["vendors"]
    require(isinstance(vendors, dict) and len(vendors) >= 2, "vendors")
    compiled_vendors: dict[str, Any] = {}
    vendor_fields = {"vendor_id", "frame_id", "channel_order", "position_scale_to_si", "velocity_scale_to_si", "effort_scale_to_si", "axis_sign", "position_zero_raw", "timestamp_scale_to_s", "timestamp_zero_raw"}
    canonical_names = list(channel_by_name)
    vendor_ids: set[str] = set()
    for vendor_key in sorted(vendors):
        vendor = exact_fields(vendors[vendor_key], vendor_fields, "vendor")
        order = vendor["channel_order"]
        require(isinstance(vendor["vendor_id"], str) and vendor["vendor_id"] not in vendor_ids, "vendor identity")
        require(isinstance(vendor["frame_id"], str) and vendor["frame_id"], "vendor frame")
        require(isinstance(order, list) and len(order) == len(canonical_names) and set(order) == set(canonical_names) and len(order) == len(set(order)), "vendor channel bijection")
        for field in ("position_scale_to_si", "velocity_scale_to_si", "effort_scale_to_si"):
            require(isinstance(vendor[field], list) and len(vendor[field]) == len(order) and all(finite_positive(value) for value in vendor[field]), f"vendor {field}")
        require(isinstance(vendor["axis_sign"], list) and len(vendor["axis_sign"]) == len(order) and all(value in (-1, 1, -1.0, 1.0) for value in vendor["axis_sign"]), "vendor axis sign")
        require(isinstance(vendor["position_zero_raw"], list) and len(vendor["position_zero_raw"]) == len(order) and all(isinstance(value, (int, float)) and math.isfinite(float(value)) for value in vendor["position_zero_raw"]), "vendor position zero")
        require(finite_positive(vendor["timestamp_scale_to_s"]) and isinstance(vendor["timestamp_zero_raw"], (int, float)) and math.isfinite(float(vendor["timestamp_zero_raw"])), "vendor clock")
        vendor_ids.add(vendor["vendor_id"])
        compiled_vendors[vendor_key] = {**vendor, "configuration_identity": identity(vendor)}

    core = {
        "embodiment_id": name,
        "root_frame": source["root_frame"],
        "frames": frames,
        "channels": channels,
        "canonical_channel_order": canonical_names,
        "capabilities": sorted(compiled_capabilities, key=lambda item: item["family"]),
        "vendors": compiled_vendors,
    }
    return {**core, "embodiment_identity": identity(core)}


def compile_manifest(source: Any) -> dict[str, Any]:
    exact_fields(source, {"schema", "protocol_identity", "deployment_target", "embodiments", "timing", "authority"}, "source")
    require(source["schema"] == "worldmodel.variable-embodiment-source.v1", "source schema")
    require(source["deployment_target"] == "virtual_only" and source["authority"] == {"virtual_dispatch_requires_gateway": True, "physical_execution_authorized": False}, "authority boundary")
    require(isinstance(source["protocol_identity"], str) and source["protocol_identity"], "protocol identity")
    timing = exact_fields(source["timing"], {"maximum_age_s", "maximum_future_lead_s", "negotiation_ttl_s", "process_timeout_s", "maximum_output_bytes"}, "timing")
    require(all(finite_positive(timing[key]) for key in ("maximum_age_s", "maximum_future_lead_s", "negotiation_ttl_s", "process_timeout_s", "maximum_output_bytes")), "timing bounds")
    require(isinstance(source["embodiments"], dict) and len(source["embodiments"]) >= 2, "embodiment set")
    compiled = {name: compile_embodiment(name, source["embodiments"][name]) for name in sorted(source["embodiments"])}
    body = {
        "schema": "worldmodel.compiled-variable-embodiment-manifest.v1",
        "protocol_identity": source["protocol_identity"],
        "source_identity": identity(source),
        "embodiments": compiled,
        "timing": timing,
        "authority": source["authority"],
        "physical_execution_authorized": False,
    }
    return {**body, "manifest_identity": identity(body)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = compile_manifest(json.loads(args.source.read_text(encoding="utf-8")))
        if args.output:
            args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"status": "compiled", "manifest_identity": result["manifest_identity"], "embodiments": sorted(result["embodiments"]), "physical_execution_authorized": False}, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "refused", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
