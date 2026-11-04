#!/usr/bin/env python3
"""Adversarial state, action, lifecycle, and process Gauntlet for Round 628."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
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


def make_selection(negotiation: Any, manifest: dict[str, Any], session: str) -> dict[str, Any]:
    embodiment_id = "arm6_gripper"
    families = [item["family"] for item in manifest["embodiments"][embodiment_id]["capabilities"]]
    request = {"schema": "worldmodel.capability-negotiation-request.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_id": embodiment_id, "session_id": session, "sequence": 0, "issued_at_s": 0.0, "expires_at_s": 60.0, "reasoning_required": families, "adapter_supported": families, "device_supported": families, "gateway_permitted": families, "physical_execution_authorized": False}
    return negotiation.Negotiator(manifest).negotiate(request, 0.0)


def fixture(modules: dict[str, Any], manifest: dict[str, Any], session: str) -> tuple[Any, dict[str, Any], dict[str, Any], dict[str, Any]]:
    selection = make_selection(modules["negotiation"], manifest, session)
    adapter = modules["adapter"].Adapter(manifest, selection, "arm_metric")
    device = modules["device"].Device(manifest, selection, "arm_metric")
    state = adapter.telemetry(device.telemetry(), 0.0)
    capability = max(selection["selected_capabilities"], key=lambda item: item["dimension"])
    core = {"schema": "worldmodel.typed-action-proposal.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_identity": selection["embodiment_identity"], "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": 0, "state_sequence": 0, "state_identity": state["state_identity"], "family": capability["family"], "channels": list(capability["channels"]), "unit": capability["unit"], "values": [0.1 * float(bound) for bound in capability["absolute_bounds"]], "analysis_only": True, "physical_execution_authorized": False}
    return selection, state, {**core, "proposal_digest": identity(core)}, capability


def reseal(value: dict[str, Any], digest_field: str) -> dict[str, Any]:
    result = copy.deepcopy(value)
    result[digest_field] = identity({key: item for key, item in result.items() if key != digest_field})
    return result


def require_latched_hold(decision: dict[str, Any], label: str) -> None:
    require(decision["latched"] and decision["command_family"] == "hold", f"{label} not latched hold")
    require(decision["channels"] == [] and decision["values"] == [] and not decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], f"{label} leaked authority")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "round-628-compiled-variable-embodiments.json")
    parser.add_argument("--gateway", type=Path, default=ROOT / "runtime" / "round628_variable_typed_safety_gateway.py")
    parser.add_argument("--negotiator", type=Path, default=ROOT / "runtime" / "round628_capability_negotiator.py")
    parser.add_argument("--adapter", type=Path, default=ROOT / "runtime" / "round628_typed_variable_embodiment_adapter.py")
    parser.add_argument("--device", type=Path, default=ROOT / "simulators" / "round628_variable_vendor_device.py")
    parser.add_argument("--transport", type=Path, default=ROOT / "runtime" / "round624_virtual_process_transport.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    modules = {
        "gateway": load("round628_adversarial_gateway", args.gateway),
        "negotiation": load("round628_adversarial_negotiation", args.negotiator),
        "adapter": load("round628_adversarial_adapter", args.adapter),
        "device": load("round628_adversarial_device", args.device),
        "transport": load("round628_adversarial_transport", args.transport),
    }
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))

    state_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool, float]] = {
        "missing_field": (lambda x: x.pop("velocity_si"), True, 0.0),
        "extra_field": (lambda x: x.__setitem__("undeclared", True), True, 0.0),
        "manifest_identity": (lambda x: x.__setitem__("manifest_identity", "0" * 64), True, 0.0),
        "embodiment_identity": (lambda x: x.__setitem__("embodiment_identity", "0" * 64), True, 0.0),
        "selection_identity": (lambda x: x.__setitem__("selection_identity", "0" * 64), True, 0.0),
        "session_identity": (lambda x: x.__setitem__("session_id", "wrong"), True, 0.0),
        "state_digest": (lambda x: x.__setitem__("position_si", [0.1] * len(x["position_si"])), False, 0.0),
        "sequence": (lambda x: x.__setitem__("sequence", 1), True, 0.0),
        "stale": (lambda x: x.__setitem__("timestamp_s", -1.0), True, 0.0),
        "future": (lambda x: x.__setitem__("timestamp_s", 1.0), True, 0.0),
        "channel_order": (lambda x: x["channel_names"].reverse(), True, 0.0),
        "channel_kind": (lambda x: x["channel_kinds"].__setitem__(0, "prismatic"), True, 0.0),
        "dimension": (lambda x: x["effort_si"].pop(), True, 0.0),
        "nonfinite": (lambda x: x["velocity_si"].__setitem__(0, float("nan")), False, 0.0),
        "out_of_range": (lambda x: x["position_si"].__setitem__(0, 1000.0), True, 0.0),
        "physical_authority": (lambda x: x.__setitem__("physical_execution_authorized", True), True, 0.0),
    }
    state_faults: dict[str, list[str]] = {}
    for name, (mutation, seal, now) in state_mutations.items():
        selection, state, proposed, _ = fixture(modules, manifest, f"state-{name}")
        mutation(state)
        if seal:
            state = reseal(state, "state_identity")
        gateway = modules["gateway"].Gateway(manifest, selection, "virtual_active")
        decision = gateway.cycle(state, proposed, now)
        require_latched_hold(decision, f"state {name}")
        require(gateway.next_sequence == 0, f"state {name} advanced")
        state_faults[name] = decision["hazards"]

    proposal_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool]] = {
        "missing_field": (lambda x: x.pop("unit"), True),
        "extra_field": (lambda x: x.__setitem__("undeclared", True), True),
        "manifest_identity": (lambda x: x.__setitem__("manifest_identity", "0" * 64), True),
        "selection_identity": (lambda x: x.__setitem__("selection_identity", "0" * 64), True),
        "state_sequence": (lambda x: x.__setitem__("state_sequence", 1), True),
        "state_identity": (lambda x: x.__setitem__("state_identity", "0" * 64), True),
        "digest": (lambda x: x["values"].__setitem__(0, 0.0), False),
        "family": (lambda x: x.__setitem__("family", "unknown"), True),
        "channel_order": (lambda x: x["channels"].reverse(), True),
        "unit": (lambda x: x.__setitem__("unit", "degree"), True),
        "dimension": (lambda x: x["values"].append(0.0), True),
        "nonfinite": (lambda x: x["values"].__setitem__(0, float("nan")), False),
        "out_of_range": (lambda x: x["values"].__setitem__(0, 1000.0), True),
        "analysis_only": (lambda x: x.__setitem__("analysis_only", False), True),
        "physical_authority": (lambda x: x.__setitem__("physical_execution_authorized", True), True),
    }
    proposal_faults: dict[str, list[str]] = {}
    for name, (mutation, seal) in proposal_mutations.items():
        selection, state, proposed, _ = fixture(modules, manifest, f"proposal-{name}")
        mutation(proposed)
        if seal:
            proposed = reseal(proposed, "proposal_digest")
        gateway = modules["gateway"].Gateway(manifest, selection, "virtual_active")
        decision = gateway.cycle(state, proposed, 0.0)
        require_latched_hold(decision, f"proposal {name}")
        require(gateway.next_sequence == 0, f"proposal {name} advanced")
        proposal_faults[name] = decision["hazards"]

    def nominal_gateway(session: str) -> tuple[Any, dict[str, Any], dict[str, Any]]:
        selection, state, proposed, _ = fixture(modules, manifest, session)
        gateway = modules["gateway"].Gateway(manifest, selection, "virtual_active")
        decision = gateway.cycle(state, proposed, 0.0)
        require(decision["virtual_dispatch_authorized"], "lifecycle fixture")
        return gateway, selection, decision

    acknowledgement_faults: dict[str, list[str]] = {}
    ack_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool]] = {
        "decision_identity": (lambda x: x.__setitem__("decision_id", "wrong"), True),
        "decision_digest": (lambda x: x.__setitem__("decision_digest", "0" * 64), True),
        "command_digest": (lambda x: x.__setitem__("command_digest", "short"), True),
        "accepted_false": (lambda x: x.__setitem__("accepted", False), True),
        "physical_authority": (lambda x: x.__setitem__("physical_execution_authorized", True), True),
        "payload_digest": (lambda x: x.__setitem__("command_digest", "b" * 64), False),
    }
    for name, (mutation, seal) in ack_mutations.items():
        gateway, selection, decision = nominal_gateway(f"ack-{name}")
        core = {"schema": "worldmodel.variable-command-acknowledgement.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": 0, "decision_id": decision["decision_id"], "decision_digest": decision["decision_digest"], "command_digest": "a" * 64, "accepted": True, "physical_execution_authorized": False}
        frame = {**core, "payload_digest": identity(core)}
        mutation(frame)
        if seal:
            frame = reseal(frame, "payload_digest")
        refused = gateway.acknowledge(frame, 0.001)
        require(refused["status"] == "refused" and refused["latched"], f"ack {name}")
        acknowledgement_faults[name] = refused["hazards"]

    outcome_faults: dict[str, list[str]] = {}
    out_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool]] = {
        "decision_identity": (lambda x: x.__setitem__("decision_id", "wrong"), True),
        "command_digest": (lambda x: x.__setitem__("command_digest", "b" * 64), True),
        "family": (lambda x: x.__setitem__("family", "unknown"), True),
        "channels": (lambda x: x["channels"].reverse(), True),
        "unit": (lambda x: x.__setitem__("unit", "degree"), True),
        "dimension": (lambda x: x["realized_values"].append(0.0), True),
        "nonfinite": (lambda x: x["realized_values"].__setitem__(0, float("nan")), False),
        "out_of_range": (lambda x: x["realized_values"].__setitem__(0, 1000.0), True),
        "physical_authority": (lambda x: x.__setitem__("physical_execution_authorized", True), True),
        "payload_digest": (lambda x: x["realized_values"].__setitem__(0, 0.0), False),
    }
    for name, (mutation, seal) in out_mutations.items():
        gateway, selection, decision = nominal_gateway(f"outcome-{name}")
        ack_core = {"schema": "worldmodel.variable-command-acknowledgement.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": 0, "decision_id": decision["decision_id"], "decision_digest": decision["decision_digest"], "command_digest": "a" * 64, "accepted": True, "physical_execution_authorized": False}
        require(gateway.acknowledge({**ack_core, "payload_digest": identity(ack_core)}, 0.001)["status"] == "accepted", "outcome ack fixture")
        core = {"schema": "worldmodel.variable-command-outcome.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": 0, "decision_id": decision["decision_id"], "command_digest": "a" * 64, "family": decision["command_family"], "channels": list(decision["channels"]), "unit": decision["unit"], "realized_values": list(decision["values"]), "physical_execution_authorized": False}
        frame = {**core, "payload_digest": identity(core)}
        mutation(frame)
        if seal:
            frame = reseal(frame, "payload_digest")
        refused = gateway.outcome(frame, 0.002)
        require(refused["status"] == "refused" and refused["latched"], f"outcome {name}")
        outcome_faults[name] = refused["hazards"]

    process_commands = {
        "crash": [sys.executable, "-c", "raise RuntimeError('fault')"],
        "hang": [sys.executable, "-c", "import time;time.sleep(2)"],
        "malformed_output": [sys.executable, "-c", "print('{bad')"],
        "oversized_output": [sys.executable, "-c", "print('x'*5000)"],
        "nonfinite_output": [sys.executable, "-c", "print('{\"x\":NaN}')"],
    }
    process_faults: dict[str, str] = {}
    for source in ("compiler", "negotiator", "adapter", "device"):
        for name, command in process_commands.items():
            bounded = modules["transport"].run_bounded_json(command, timeout_s=0.02 if name == "hang" else 2.0, maximum_output_bytes=256)
            expected = "timeout" if name == "hang" else name
            require(not bounded.accepted and bounded.fault == expected, f"process classification {source}/{name}")
            selection = make_selection(modules["negotiation"], manifest, f"process-{source}-{name}")
            gateway = modules["gateway"].Gateway(manifest, selection, "virtual_active")
            request = modules["transport"].fault_request(source, bounded, 10.0)
            require(request is not None, "process fault request")
            decision = gateway.external_fault(request["source"], request["fault"], request["now_s"])
            require_latched_hold(decision, f"process {source}/{name}")
            process_faults[f"{source}/{name}"] = decision["hazards"][0]

    result = {"state_faults": state_faults, "proposal_faults": proposal_faults, "acknowledgement_faults": acknowledgement_faults, "outcome_faults": outcome_faults, "gateway_owned_process_faults": process_faults, "total_atomic_faults": len(state_faults) + len(proposal_faults) + len(acknowledgement_faults) + len(outcome_faults) + len(process_faults), "physical_execution_authorized": False}
    evidence = {"schema": "worldmodel.round628-variable-typed-gateway-adversarial-evidence.v1", "status": "pass", "results": result, "evidence_identity": identity(result), "physical_execution_authorized": False}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round628-variable-typed-gateway-adversarial-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
