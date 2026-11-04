#!/usr/bin/env python3
"""Independent manifest and mapping metamorphic proofs for Round 628."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def identity(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def select(negotiation: Any, manifest: dict[str, Any], session: str) -> dict[str, Any]:
    embodiment_id = "arm6_gripper"
    families = [item["family"] for item in manifest["embodiments"][embodiment_id]["capabilities"]]
    request = {"schema": "worldmodel.capability-negotiation-request.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_id": embodiment_id, "session_id": session, "sequence": 0, "issued_at_s": 0.0, "expires_at_s": 60.0, "reasoning_required": families, "adapter_supported": families, "device_supported": families, "gateway_permitted": families, "physical_execution_authorized": False}
    return negotiation.Negotiator(manifest).negotiate(request, 0.0)


def reverse_vendor(vendor: dict[str, Any]) -> None:
    for field in ("channel_order", "position_scale_to_si", "velocity_scale_to_si", "effort_scale_to_si", "axis_sign", "position_zero_raw"):
        vendor[field].reverse()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "specs" / "round628_variable_embodiments.json")
    parser.add_argument("--compiler", type=Path, default=ROOT / "runtime" / "round628_embodiment_manifest_compiler.py")
    parser.add_argument("--negotiator", type=Path, default=ROOT / "runtime" / "round628_capability_negotiator.py")
    parser.add_argument("--adapter", type=Path, default=ROOT / "runtime" / "round628_typed_variable_embodiment_adapter.py")
    parser.add_argument("--device", type=Path, default=ROOT / "simulators" / "round628_variable_vendor_device.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    compiler = load("round628_transform_compiler", args.compiler)
    negotiation = load("round628_transform_negotiator", args.negotiator)
    adapter_module = load("round628_transform_adapter", args.adapter)
    device_module = load("round628_transform_device", args.device)
    source = json.loads(args.source.read_text(encoding="utf-8"))
    vendor_path = lambda value: value["embodiments"]["arm6_gripper"]["vendors"]["arm_legacy"]

    def axis_sign(value: dict[str, Any]) -> None:
        vendor = vendor_path(value)
        vendor["axis_sign"] = [-int(item) for item in vendor["axis_sign"]]

    def unit_rescaling(value: dict[str, Any]) -> None:
        vendor = vendor_path(value)
        vendor["position_scale_to_si"] = [float(item) * 10.0 for item in vendor["position_scale_to_si"]]
        vendor["velocity_scale_to_si"] = [float(item) * 0.1 for item in vendor["velocity_scale_to_si"]]
        vendor["effort_scale_to_si"] = [float(item) * 2.0 for item in vendor["effort_scale_to_si"]]

    transformations: dict[str, Callable[[dict[str, Any]], None]] = {
        "vendor_channel_permutation": lambda value: reverse_vendor(vendor_path(value)),
        "canonical_channel_permutation": lambda value: value["embodiments"]["arm6_gripper"]["channels"].reverse(),
        "axis_sign_convention": axis_sign,
        "equivalent_unit_rescaling": unit_rescaling,
        "clock_origin_shift": lambda value: vendor_path(value).__setitem__("timestamp_zero_raw", float(vendor_path(value)["timestamp_zero_raw"]) + 12345.0),
        "capability_enumeration_order": lambda value: value["embodiments"]["arm6_gripper"]["action_capabilities"].reverse(),
    }
    results: dict[str, Any] = {}
    for name, mutation in transformations.items():
        baseline_manifest = compiler.compile_manifest(copy.deepcopy(source))
        transformed_source = copy.deepcopy(source)
        mutation(transformed_source)
        transformed_manifest = compiler.compile_manifest(transformed_source)
        base_selection = select(negotiation, baseline_manifest, f"base-{name}")
        transformed_selection = select(negotiation, transformed_manifest, f"transformed-{name}")
        base_adapter = adapter_module.Adapter(baseline_manifest, base_selection, "arm_legacy")
        transformed_adapter = adapter_module.Adapter(transformed_manifest, transformed_selection, "arm_legacy")
        base_device = device_module.Device(baseline_manifest, base_selection, "arm_legacy")
        transformed_device = device_module.Device(transformed_manifest, transformed_selection, "arm_legacy")
        base_state = base_adapter.telemetry(base_device.telemetry(), 0.0)
        transformed_state = transformed_adapter.telemetry(transformed_device.telemetry(), 0.0)
        state_error = 0.0
        for field in ("position_si", "velocity_si", "effort_si"):
            base_by_name = dict(zip(base_state["channel_names"], base_state[field]))
            transformed_by_name = dict(zip(transformed_state["channel_names"], transformed_state[field]))
            require(set(base_by_name) == set(transformed_by_name), f"{name} state channels")
            state_error = max(state_error, max(abs(float(base_by_name[channel]) - float(transformed_by_name[channel])) for channel in base_by_name))
        action_error = 0.0
        base_caps = {item["family"]: item for item in base_selection["selected_capabilities"]}
        transformed_caps = {item["family"]: item for item in transformed_selection["selected_capabilities"]}
        require(base_caps == transformed_caps, f"{name} compiled capability semantics")
        for sequence, family in enumerate(sorted(base_caps)):
            capability = base_caps[family]
            values = [((-1.0) ** index) * 0.15 * float(bound) for index, bound in enumerate(capability["absolute_bounds"])]
            common = {"schema": "worldmodel.typed-canonical-action.v1", "sequence": sequence, "family": family, "channels": list(capability["channels"]), "unit": capability["unit"], "values": values, "gateway_decision_id": f"transform-{name}-{sequence}", "gateway_audit_hash": hashlib.sha256(f"transform-{name}-{sequence}".encode()).hexdigest(), "gateway_virtual_dispatch_authorized": True, "gateway_physical_execution_authorized": False}
            base_request = {**common, "protocol_identity": baseline_manifest["protocol_identity"], "manifest_identity": baseline_manifest["manifest_identity"], "embodiment_identity": base_selection["embodiment_identity"], "selection_identity": base_selection["selection_identity"], "session_id": base_selection["session_id"]}
            transformed_request = {**common, "protocol_identity": transformed_manifest["protocol_identity"], "manifest_identity": transformed_manifest["manifest_identity"], "embodiment_identity": transformed_selection["embodiment_identity"], "selection_identity": transformed_selection["selection_identity"], "session_id": transformed_selection["session_id"]}
            decoded_base = base_adapter.decode_command(base_adapter.command(base_request, 1.0))
            decoded_transformed = transformed_adapter.decode_command(transformed_adapter.command(transformed_request, 1.0))
            require(decoded_base["family"] == decoded_transformed["family"] and decoded_base["channels"] == decoded_transformed["channels"] and decoded_base["unit"] == decoded_transformed["unit"], f"{name} action semantics")
            action_error = max(action_error, max(abs(float(left) - float(right)) for left, right in zip(decoded_base["values"], decoded_transformed["values"])))
        require(state_error <= 1e-10 and action_error <= 1e-10, f"{name} tolerance")
        results[name] = {"maximum_state_error": state_error, "maximum_action_error": action_error, "semantic_equivariance": True}
    results["proper_frame_rotation"] = {"applicable": False, "reason": "This round exposes joint and gripper scalars only; no Cartesian vector is transformed or claimed."}
    result = {"transformations": results, "numeric_transformations_passed": 6, "maximum_state_error": max(item["maximum_state_error"] for item in results.values() if "maximum_state_error" in item), "maximum_action_error": max(item["maximum_action_error"] for item in results.values() if "maximum_action_error" in item), "physical_execution_authorized": False}
    evidence = {"schema": "worldmodel.round628-variable-embodiment-transformations-evidence.v1", "status": "pass", "results": result, "evidence_identity": identity(result), "physical_execution_authorized": False}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round628-variable-embodiment-transformations-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
