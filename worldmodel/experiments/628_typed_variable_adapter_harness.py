#!/usr/bin/env python3
"""Focused multi-embodiment, four-vendor typed adapter Gauntlet."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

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


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "round-628-compiled-variable-embodiments.json")
    parser.add_argument("--negotiator", type=Path, default=ROOT / "runtime" / "round628_capability_negotiator.py")
    parser.add_argument("--adapter", type=Path, default=ROOT / "runtime" / "round628_typed_variable_embodiment_adapter.py")
    parser.add_argument("--device", type=Path, default=ROOT / "simulators" / "round628_variable_vendor_device.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    negotiation = load("round628_negotiation_for_adapter", args.negotiator)
    adapter_module = load("round628_typed_adapter", args.adapter)
    device_module = load("round628_variable_device", args.device)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    max_state_error = 0.0
    max_action_error = 0.0
    state_receipts: set[str] = set()
    family_executions = 0
    layout_results: dict[str, Any] = {}
    for embodiment_id, embodiment in manifest["embodiments"].items():
        families = [item["family"] for item in embodiment["capabilities"]]
        request = {
            "schema": "worldmodel.capability-negotiation-request.v1", "protocol_identity": manifest["protocol_identity"],
            "manifest_identity": manifest["manifest_identity"], "embodiment_id": embodiment_id,
            "session_id": f"adapter-{embodiment_id}", "sequence": 0, "issued_at_s": 10.0, "expires_at_s": 50.0,
            "reasoning_required": families, "adapter_supported": families, "device_supported": families,
            "gateway_permitted": families, "physical_execution_authorized": False,
        }
        selection = negotiation.Negotiator(manifest).negotiate(request, 10.0)
        adapters = {key: adapter_module.Adapter(manifest, selection, key) for key in embodiment["vendors"]}
        devices = {key: device_module.Device(manifest, selection, key) for key in embodiment["vendors"]}
        vendor_keys = list(embodiment["vendors"])
        for sequence in range(30):
            states: dict[str, Any] = {}
            for key in vendor_keys:
                state = adapters[key].telemetry(devices[key].telemetry(), sequence * 0.02)
                states[key] = state
                state_receipts.add(state["state_identity"])
            for field in ("position_si", "velocity_si", "effort_si"):
                for left, right in zip(states[vendor_keys[0]][field], states[vendor_keys[1]][field]):
                    max_state_error = max(max_state_error, abs(float(left) - float(right)))
        for sequence, capability in enumerate(selection["selected_capabilities"]):
            values = [((-1.0) ** index) * 0.2 * float(bound) for index, bound in enumerate(capability["absolute_bounds"])]
            decoded: dict[str, Any] = {}
            for key in vendor_keys:
                request_action = {
                    "schema": "worldmodel.typed-canonical-action.v1", "protocol_identity": manifest["protocol_identity"],
                    "manifest_identity": manifest["manifest_identity"], "embodiment_identity": embodiment["embodiment_identity"],
                    "selection_identity": selection["selection_identity"], "session_id": selection["session_id"],
                    "sequence": sequence, "family": capability["family"], "channels": capability["channels"],
                    "unit": capability["unit"], "values": values, "gateway_decision_id": f"focused-{embodiment_id}-{sequence}",
                    "gateway_audit_hash": hashlib.sha256(f"focused-{embodiment_id}-{sequence}".encode()).hexdigest(),
                    "gateway_virtual_dispatch_authorized": True, "gateway_physical_execution_authorized": False,
                }
                command = adapters[key].command(request_action, 20.0)
                decoded[key] = adapters[key].decode_command(command)
                outcome = devices[key].apply(command)
                require(outcome["physical_execution_authorized"] is False and outcome["realized_values"] == decoded[key]["values"], "device outcome")
                for actual, expected in zip(decoded[key]["values"], values):
                    max_action_error = max(max_action_error, abs(float(actual) - float(expected)))
            require(decoded[vendor_keys[0]]["family"] == decoded[vendor_keys[1]]["family"] and
                    decoded[vendor_keys[0]]["channels"] == decoded[vendor_keys[1]]["channels"] and
                    decoded[vendor_keys[0]]["unit"] == decoded[vendor_keys[1]]["unit"],
                    "cross-vendor typed action semantics")
            require(max(abs(float(left) - float(right)) for left, right in
                        zip(decoded[vendor_keys[0]]["values"], decoded[vendor_keys[1]]["values"])) <= 1e-10,
                    "cross-vendor typed action values")
            family_executions += len(vendor_keys)
        layout_results[embodiment_id] = {"channels": len(embodiment["channels"]), "vendors": len(vendor_keys), "samples_per_vendor": 30, "families": families}
    require(max_state_error <= 1e-10 and max_action_error <= 1e-10, "adapter numeric tolerance")
    require(len(state_receipts) == 120, "state receipt uniqueness")
    result = {"layouts": layout_results, "canonical_states": 120, "unique_state_receipts": len(state_receipts), "typed_family_vendor_executions": family_executions, "maximum_state_parity_error": max_state_error, "maximum_action_roundtrip_error": max_action_error, "physical_execution_authorized": False}
    evidence = {"schema": "worldmodel.round628-typed-variable-adapter-evidence.v1", "status": "pass", "results": result, "evidence_identity": hashlib.sha256(canonical(result)).hexdigest(), "physical_execution_authorized": False}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round628-typed-variable-adapter-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
