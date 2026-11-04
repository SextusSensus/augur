#!/usr/bin/env python3
"""Focused bidirectional conformance Gauntlet for Round 627."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


adapter_module = load("round627_adapter", Path(os.environ.get(
    "WORLDMODEL_ROUND627_ADAPTER", ROOT / "runtime" / "round627_declarative_robot_adapter.py")))
device_module = load("round627_device", Path(os.environ.get(
    "WORLDMODEL_ROUND627_DEVICE", ROOT / "simulators" / "round627_virtual_vendor_device.py")))
gateway_harness = load("round624_gateway_harness", ROOT / "experiments" / "624_independent_runtime_safety_shadow_deployment_harness.py")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def reseal(frame: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(frame)
    result["payload_digest"] = adapter_module.digest(result, ("payload_digest",))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=ROOT / "specs" / "round627_declarative_company_robot_adapter.json")
    parser.add_argument("--gateway-config", type=Path, default=ROOT / "configs" / "round624_runtime_safety_shadow_deployment.json")
    parser.add_argument("--gateway", type=Path, default=ROOT / "runtime" / "round624_independent_safety_gateway.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    gateway_config = json.loads(args.gateway_config.read_text(encoding="utf-8"))
    tolerance = float(protocol["canonical"]["numeric_tolerance"])
    devices = {key: device_module.Device(protocol, key, f"round627-{key}") for key in protocol["vendors"]}
    adapters = {key: adapter_module.Adapter(protocol, key, f"round627-{key}") for key in protocol["vendors"]}
    parity_errors: list[float] = []
    command_errors: list[float] = []
    receipt_hashes: set[str] = set()
    for sequence in range(int(protocol["canonical"]["samples"])):
        time_s = sequence * float(protocol["canonical"]["sample_period_s"])
        states: dict[str, dict[str, Any]] = {}
        for key in protocol["vendors"]:
            telemetry = devices[key].telemetry()
            require(telemetry["status"] == "telemetry", "device telemetry")
            mapped = adapters[key].telemetry(telemetry["frame"], time_s)
            require(mapped["status"] == "state" and mapped["physical_execution_authorized"] is False, "adapter state")
            states[key] = mapped["state"]
            receipt_hashes.add(mapped["state"]["state_identity"])
        for field in ("joint_position_rad", "joint_velocity_rad_s", "joint_effort_nm"):
            parity_errors.extend(abs(float(left) - float(right)) for left, right in zip(states["alpha"][field], states["beta"][field]))
        action = [0.4 * math.cos(0.1 * sequence), -0.3 * math.sin(0.2 * sequence)]
        decoded: dict[str, list[float]] = {}
        for key in protocol["vendors"]:
            command = adapters[key].command({
                "sequence": sequence, "canonical_effort_nm": action,
                "gateway_decision_id": f"round627-decision-{sequence}",
                "gateway_audit_hash": hashlib.sha256(f"audit-{sequence}".encode()).hexdigest(),
                "gateway_virtual_dispatch_authorized": True,
                "gateway_physical_execution_authorized": False,
            })["command"]
            decoded[key] = adapters[key].decode_command(command)
            outcome = devices[key].apply(command)
            require(outcome["status"] == "accepted" and outcome["physical_execution_authorized"] is False, "device command outcome")
            require(outcome["outcome"]["canonical_effort_nm"] == decoded[key], "device/adapter command decode mismatch")
            command_errors.extend(abs(float(left) - float(right)) for left, right in zip(decoded[key], action))
        require(all(abs(float(left) - float(right)) <= tolerance for left, right in zip(decoded["alpha"], decoded["beta"])), "vendor action equivariance")
    require(max(parity_errors, default=0.0) <= tolerance, "canonical telemetry parity")
    require(max(command_errors, default=0.0) <= tolerance, "canonical command roundtrip")
    require(len(receipt_hashes) == 60, "state receipts not unique")

    base_device = device_module.Device(protocol, "alpha", "fault-fixture")
    base = base_device.telemetry()["frame"]
    faults = {
        "digest": lambda frame: frame.__setitem__("payload_digest", "0" * 64),
        "missing_joint": lambda frame: frame["payload"]["joint_names"].pop(),
        "nonfinite": lambda frame: frame["payload"]["position_raw"].__setitem__(0, float("nan")),
        "wrong_frame": lambda frame: frame["payload"].__setitem__("frame_id", "wrong"),
        "config_identity": lambda frame: frame.__setitem__("configuration_identity", "0" * 64),
        "future_time": lambda frame: frame["payload"].__setitem__("timestamp_raw", 10.0),
        "unknown_joint": lambda frame: frame["payload"]["joint_names"].__setitem__(0, "unknown"),
        "duplicate_joint": lambda frame: frame["payload"].__setitem__("joint_names", ["shoulder", "shoulder"]),
        "missing_field": lambda frame: frame["payload"].pop("velocity_raw"),
        "extra_field": lambda frame: frame["payload"].__setitem__("undeclared_unit", "degree"),
        "stale_time": lambda frame: frame["payload"].__setitem__("timestamp_raw", -1.0),
        "out_of_range": lambda frame: frame["payload"]["position_raw"].__setitem__(0, 1000.0),
    }
    refusals: dict[str, str] = {}
    for name, mutation in faults.items():
        fixture = adapter_module.Adapter(protocol, "alpha", f"fault-{name}")
        frame = copy.deepcopy(base)
        mutation(frame)
        if name not in {"digest", "nonfinite", "config_identity"}:
            frame = reseal(frame)
        before = canonical({"sequence": fixture.last_telemetry_sequence})
        try:
            fixture.telemetry(frame, 0.0)
            raise AssertionError(f"{name} accepted")
        except ValueError as error:
            refusals[name] = str(error)
        require(before == canonical({"sequence": fixture.last_telemetry_sequence}), f"{name} partially advanced adapter")
    replay_fixture = adapter_module.Adapter(protocol, "alpha", "fault-replay")
    replay_fixture.telemetry(base, 0.0)
    try:
        replay_fixture.telemetry(base, 0.0)
        raise AssertionError("replay accepted")
    except ValueError as error:
        refusals["replay"] = str(error)

    reordered_device = device_module.Device(protocol, "alpha", "fault-reorder")
    first_frame = reordered_device.telemetry()["frame"]
    second_frame = reordered_device.telemetry()["frame"]
    reorder_fixture = adapter_module.Adapter(protocol, "alpha", "fault-reorder")
    try:
        reorder_fixture.telemetry(second_frame, 0.02)
        raise AssertionError("reordered telemetry accepted")
    except ValueError as error:
        refusals["reorder"] = str(error)
    require(reorder_fixture.last_telemetry_sequence == -1, "reorder partially advanced adapter")

    command_fixture = adapter_module.Adapter(protocol, "alpha", "fault-command")
    command_base = {
        "sequence": 0, "canonical_effort_nm": [99.0, 0.0],
        "gateway_decision_id": "decision", "gateway_audit_hash": "0" * 64,
        "gateway_virtual_dispatch_authorized": True,
        "gateway_physical_execution_authorized": False,
    }
    try:
        command_fixture.command(command_base)
        raise AssertionError("out-of-range command accepted")
    except ValueError as error:
        refusals["out_of_range_action"] = str(error)
    require(command_fixture.last_command_sequence == -1, "bad action partially advanced adapter")

    bad_protocol = copy.deepcopy(protocol)
    bad_protocol["vendors"]["alpha"]["telemetry_joint_order"] = ["shoulder", "shoulder"]
    try:
        adapter_module.Adapter(bad_protocol, "alpha", "bad-config")
        raise AssertionError("nonbijective mapping accepted")
    except ValueError as error:
        refusals["nonbijective_configuration"] = str(error)

    # The independent Round 624 process owns authority.  Real decisions, acknowledgements,
    # and outcomes are carried through both vendor layouts; shadow mode never reaches a device.
    gateway_results: dict[str, Any] = {"virtual_active": {}, "shadow": {}}
    for vendor_key in protocol["vendors"]:
        active = gateway_harness.Client(args.gateway, args.gateway_config, "virtual_active", f"round627-active-{vendor_key}")
        active_device = device_module.Device(protocol, vendor_key, f"round627-active-{vendor_key}")
        active_adapter = adapter_module.Adapter(protocol, vendor_key, f"round627-active-{vendor_key}")
        acknowledged = 0
        outcomes = 0
        try:
            for sequence in range(3):
                now = 500.0 + sequence * float(gateway_config["timing"]["control_period_s"])
                vendor_frame = active_device.telemetry()["frame"]
                # Vendor clocks start at zero; validation time is the decoded device time.
                active_adapter.telemetry(vendor_frame, sequence * float(protocol["canonical"]["sample_period_s"]))
                cycle = gateway_harness.run_cycle(active, gateway_config, sequence, now)
                decision = cycle["decision"]
                require(decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], "gateway active authority")
                command = active_adapter.command({
                    "sequence": sequence,
                    "canonical_effort_nm": list(decision["joint_effort"]),
                    "gateway_decision_id": decision["decision_id"],
                    "gateway_audit_hash": decision["audit_hash"],
                    "gateway_virtual_dispatch_authorized": decision["virtual_dispatch_authorized"],
                    "gateway_physical_execution_authorized": decision["physical_execution_authorized"],
                })["command"]
                applied = active_device.apply(command)
                require(applied["status"] == "accepted", "vendor device refused gateway command")
                ack_frame = gateway_harness.ack(gateway_config, active.session, sequence, now + 0.001, decision, cycle["command_digest"])
                ack_result = active.request({"op": "acknowledge", "now_s": now + 0.001, "frame": ack_frame})
                require(ack_result["status"] == "accepted" and not ack_result["latched"], "gateway acknowledgement")
                acknowledged += 1
                outcome_frame = gateway_harness.outcome(gateway_config, active.session, sequence, now + 0.002, decision, sequence)
                outcome_result = active.request({"op": "outcome", "now_s": now + 0.002, "frame": outcome_frame})
                require(outcome_result["status"] == "accepted" and not outcome_result["latched"], "gateway outcome")
                outcomes += 1
        finally:
            active.close()
        gateway_results["virtual_active"][vendor_key] = {"cycles": 3, "vendor_commands": 3, "acknowledged": acknowledged, "outcomes": outcomes}

        shadow = gateway_harness.Client(args.gateway, args.gateway_config, "shadow", f"round627-shadow-{vendor_key}")
        try:
            cycle = gateway_harness.run_cycle(shadow, gateway_config, 0, 600.0)
            decision = cycle["decision"]
            require(not decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], "shadow authority")
            require(decision["command_family"] == "hold", "shadow did not hold")
            gateway_results["shadow"][vendor_key] = {"cycles": 1, "vendor_commands": 0, "hold": True}
        finally:
            shadow.close()

    process_commands = {
        "crash": [sys.executable, "-c", "raise RuntimeError('injected vendor crash')"],
        "hang": [sys.executable, "-c", "import time;time.sleep(2)"],
        "malformed_output": [sys.executable, "-c", "print('{not-json')"],
        "oversized_output": [sys.executable, "-c", "import json;print(json.dumps({'x':'z'*5000}))"],
        "nonfinite_output": [sys.executable, "-c", "print('{\"value\":NaN}')"],
    }
    process_faults: dict[str, dict[str, Any]] = {}
    for index, (name, command) in enumerate(process_commands.items()):
        bounded = gateway_harness.run_bounded_json(
            command, timeout_s=0.02 if name == "hang" else 2.0, maximum_output_bytes=256)
        expected_classification = "timeout" if name == "hang" else name
        require(not bounded.accepted and bounded.fault == expected_classification, f"vendor process classification {name}")
        source = "adapter" if index % 2 == 0 else "device"
        client = gateway_harness.Client(args.gateway, args.gateway_config, "virtual_active", f"round627-process-{name}")
        try:
            request = gateway_harness.fault_request(source, bounded, 700.0 + index)
            require(request is not None, "vendor process fault request")
            decision = client.request(request)
            require(decision["latched"] and decision["command_family"] == "hold", f"vendor process {name} did not latch")
            require(not decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], f"vendor process {name} leaked authority")
            process_faults[name] = {"source": source, "classified_as": bounded.fault, "gateway_hazard": decision["hazards"][0], "hold": True}
        finally:
            client.close()

    # Metamorphic configuration changes preserve the canonical physics and action.
    transformations: dict[str, dict[str, Any]] = {}
    for name in ("joint_permutation", "axis_sign", "unit_rescaling", "time_origin_shift"):
        transformed = copy.deepcopy(protocol)
        cfg = transformed["vendors"]["beta"]
        if name == "joint_permutation":
            for field in ("telemetry_joint_order", "position_scale_to_rad", "velocity_scale_to_rad_s", "effort_scale_to_nm", "axis_sign", "position_zero_raw", "command_scale_from_nm"):
                cfg[field] = list(reversed(cfg[field]))
        elif name == "axis_sign":
            cfg["axis_sign"] = [-float(value) for value in cfg["axis_sign"]]
            cfg["command_scale_from_nm"] = [-float(value) for value in cfg["command_scale_from_nm"]]
        elif name == "unit_rescaling":
            cfg["position_scale_to_rad"] = [float(value) * 10.0 for value in cfg["position_scale_to_rad"]]
            cfg["velocity_scale_to_rad_s"] = [float(value) * 0.1 for value in cfg["velocity_scale_to_rad_s"]]
            cfg["effort_scale_to_nm"] = [float(value) * 2.0 for value in cfg["effort_scale_to_nm"]]
            cfg["command_scale_from_nm"] = [float(value) * 0.5 for value in cfg["command_scale_from_nm"]]
        else:
            cfg["timestamp_zero_raw"] = float(cfg["timestamp_zero_raw"]) + 12345.0
        baseline_device = device_module.Device(protocol, "beta", f"baseline-{name}")
        baseline_adapter = adapter_module.Adapter(protocol, "beta", f"baseline-{name}")
        variant_device = device_module.Device(transformed, "beta", f"variant-{name}")
        variant_adapter = adapter_module.Adapter(transformed, "beta", f"variant-{name}")
        baseline_state = baseline_adapter.telemetry(baseline_device.telemetry()["frame"], 0.0)["state"]
        variant_state = variant_adapter.telemetry(variant_device.telemetry()["frame"], 0.0)["state"]
        state_error = max(abs(float(a) - float(b)) for field in ("joint_position_rad", "joint_velocity_rad_s", "joint_effort_nm") for a, b in zip(baseline_state[field], variant_state[field]))
        request = {"sequence": 0, "canonical_effort_nm": [0.25, -0.15], "gateway_decision_id": "transform", "gateway_audit_hash": "1" * 64, "gateway_virtual_dispatch_authorized": True, "gateway_physical_execution_authorized": False}
        baseline_action = baseline_adapter.decode_command(baseline_adapter.command(request)["command"])
        variant_action = variant_adapter.decode_command(variant_adapter.command(request)["command"])
        action_error = max(abs(a - b) for a, b in zip(baseline_action, variant_action))
        require(state_error <= tolerance and action_error <= tolerance, f"{name} invariance")
        transformations[name] = {"maximum_state_error": state_error, "maximum_action_error": action_error}

    results = {
        "samples_per_vendor": 30, "canonical_states": 60,
        "unique_state_receipts": len(receipt_hashes),
        "maximum_canonical_parity_error": max(parity_errors, default=0.0),
        "maximum_command_roundtrip_error": max(command_errors, default=0.0),
        "bidirectional_vendor_action_equivariance": True,
        "atomic_refusals": refusals, "gateway_lifecycle": gateway_results,
        "gateway_owned_process_faults": process_faults,
        "metamorphic_transformations": transformations,
        "physical_execution_authorized": False,
    }
    evidence = {
        "schema": "worldmodel.round627-declarative-company-robot-adapter-evidence.v1",
        "protocol_identity": protocol["protocol_identity"], "status": "pass",
        "results": results, "evidence_identity": hashlib.sha256(canonical(results)).hexdigest(),
        "physical_execution_authorized": False,
    }
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round627-declarative-company-robot-adapter-evidence.v1",
                          "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
