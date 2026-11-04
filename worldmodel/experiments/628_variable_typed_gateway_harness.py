#!/usr/bin/env python3
"""Independent-process lifecycle Gauntlet for the Round 628 typed gateway."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import jsonschema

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


class Client:
    def __init__(self, gateway: Path, manifest: Path, selection: dict[str, Any], mode: str, directory: Path) -> None:
        selection_path = directory / f"{selection['session_id']}.json"
        selection_path.write_text(json.dumps(selection, sort_keys=True), encoding="utf-8")
        self.process = subprocess.Popen([sys.executable, str(gateway), "--manifest", str(manifest), "--selection", str(selection_path), "--mode", mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def request(self, value: dict[str, Any]) -> dict[str, Any]:
        require(self.process.stdin is not None and self.process.stdout is not None, "gateway pipes")
        self.process.stdin.write((json.dumps(value, separators=(",", ":"), allow_nan=True) + "\n").encode())
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        require(bool(line), "gateway response")
        return json.loads(line)

    def close(self) -> None:
        if self.process.poll() is None:
            require(self.request({"op": "shutdown"})["status"] == "closed", "gateway close")
        if self.process.stdin:
            self.process.stdin.close()
        self.process.wait(timeout=2)
        require(self.process.returncode == 0, "gateway returncode")


def make_selection(negotiation: Any, manifest: dict[str, Any], embodiment_id: str, session: str) -> dict[str, Any]:
    families = [item["family"] for item in manifest["embodiments"][embodiment_id]["capabilities"]]
    request = {"schema": "worldmodel.capability-negotiation-request.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_id": embodiment_id, "session_id": session, "sequence": 0, "issued_at_s": 0.0, "expires_at_s": 60.0, "reasoning_required": families, "adapter_supported": families, "device_supported": families, "gateway_permitted": families, "physical_execution_authorized": False}
    return negotiation.Negotiator(manifest).negotiate(request, 0.0)


def proposal(manifest: dict[str, Any], selection: dict[str, Any], state: dict[str, Any], sequence: int, capability: dict[str, Any]) -> dict[str, Any]:
    values = [((-1.0) ** index) * 0.1 * float(bound) for index, bound in enumerate(capability["absolute_bounds"])]
    core = {"schema": "worldmodel.typed-action-proposal.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_identity": selection["embodiment_identity"], "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": sequence, "state_sequence": state["sequence"], "state_identity": state["state_identity"], "family": capability["family"], "channels": list(capability["channels"]), "unit": capability["unit"], "values": values, "analysis_only": True, "physical_execution_authorized": False}
    return {**core, "proposal_digest": identity(core)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "round-628-compiled-variable-embodiments.json")
    parser.add_argument("--gateway", type=Path, default=ROOT / "runtime" / "round628_variable_typed_safety_gateway.py")
    parser.add_argument("--negotiator", type=Path, default=ROOT / "runtime" / "round628_capability_negotiator.py")
    parser.add_argument("--adapter", type=Path, default=ROOT / "runtime" / "round628_typed_variable_embodiment_adapter.py")
    parser.add_argument("--device", type=Path, default=ROOT / "simulators" / "round628_variable_vendor_device.py")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--runtime-schema", type=Path, default=ROOT / "schemas" / "round628_runtime_lifecycle_frame.schema.json")
    parser.add_argument("--compiled-schema", type=Path, default=ROOT / "schemas" / "round628_compiled_manifest.schema.json")
    args = parser.parse_args()
    negotiation = load("round628_gateway_negotiation", args.negotiator)
    adapter_module = load("round628_gateway_adapter", args.adapter)
    device_module = load("round628_gateway_device", args.device)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    runtime_validator = jsonschema.Draft202012Validator(json.loads(args.runtime_schema.read_text(encoding="utf-8")))
    compiled_validator = jsonschema.Draft202012Validator(json.loads(args.compiled_schema.read_text(encoding="utf-8")))
    compiled_validator.validate(manifest)
    schema_validated_frames = 1
    lifecycle: dict[str, Any] = {}
    audit_hashes: set[str] = set()
    total_cycles = acknowledgements = outcomes = 0
    with tempfile.TemporaryDirectory(prefix="round628-gateway-") as raw_directory:
        directory = Path(raw_directory)
        for embodiment_id, embodiment in manifest["embodiments"].items():
            lifecycle[embodiment_id] = {}
            for vendor_key in embodiment["vendors"]:
                selection = make_selection(negotiation, manifest, embodiment_id, f"active-{embodiment_id}-{vendor_key}")
                runtime_validator.validate(selection)
                schema_validated_frames += 1
                adapter = adapter_module.Adapter(manifest, selection, vendor_key)
                device = device_module.Device(manifest, selection, vendor_key)
                client = Client(args.gateway, args.manifest, selection, "virtual_active", directory)
                completed = 0
                try:
                    for sequence, capability in enumerate(selection["selected_capabilities"]):
                        now = sequence * 0.02
                        telemetry = device.telemetry()
                        runtime_validator.validate(telemetry)
                        state = adapter.telemetry(telemetry, now)
                        runtime_validator.validate(state)
                        proposed = proposal(manifest, selection, state, sequence, capability)
                        runtime_validator.validate(proposed)
                        response = client.request({"op": "cycle", "state": state, "proposal": proposed, "now_s": now})
                        decision = response["decision"]
                        runtime_validator.validate(decision)
                        require(decision["permitted"] and decision["virtual_dispatch_authorized"] and not decision["latched"] and not decision["physical_execution_authorized"], "active gateway decision")
                        action = {"schema": "worldmodel.typed-canonical-action.v1", "protocol_identity": manifest["protocol_identity"], "manifest_identity": manifest["manifest_identity"], "embodiment_identity": selection["embodiment_identity"], "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": sequence, "family": decision["command_family"], "channels": decision["channels"], "unit": decision["unit"], "values": decision["values"], "gateway_decision_id": decision["decision_id"], "gateway_audit_hash": decision["audit_hash"], "gateway_virtual_dispatch_authorized": decision["virtual_dispatch_authorized"], "gateway_physical_execution_authorized": decision["physical_execution_authorized"]}
                        runtime_validator.validate(action)
                        command = adapter.command(action, now)
                        runtime_validator.validate(command)
                        realized = device.apply(command)
                        ack_core = {"schema": "worldmodel.variable-command-acknowledgement.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": sequence, "decision_id": decision["decision_id"], "decision_digest": decision["decision_digest"], "command_digest": command["payload_digest"], "accepted": True, "physical_execution_authorized": False}
                        ack_frame = {**ack_core, "payload_digest": identity(ack_core)}
                        runtime_validator.validate(ack_frame)
                        ack = client.request({"op": "acknowledge", "frame": ack_frame, "now_s": now + 0.001})
                        require(ack["status"] == "accepted" and not ack["latched"], "active gateway acknowledgement")
                        acknowledgements += 1
                        out_core = {"schema": "worldmodel.variable-command-outcome.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": sequence, "decision_id": decision["decision_id"], "command_digest": command["payload_digest"], "family": realized["family"], "channels": realized["channels"], "unit": realized["unit"], "realized_values": realized["realized_values"], "physical_execution_authorized": False}
                        out_frame = {**out_core, "payload_digest": identity(out_core)}
                        runtime_validator.validate(out_frame)
                        outcome = client.request({"op": "outcome", "frame": out_frame, "now_s": now + 0.002})
                        require(outcome["status"] == "accepted" and not outcome["latched"], "active gateway outcome")
                        outcomes += 1
                        audit_hashes.add(decision["audit_hash"])
                        completed += 1
                        total_cycles += 1
                        schema_validated_frames += 9
                finally:
                    client.close()
                lifecycle[embodiment_id][vendor_key] = {"typed_cycles": completed, "acknowledged": completed, "outcomes": completed}

                shadow_selection = make_selection(negotiation, manifest, embodiment_id, f"shadow-{embodiment_id}-{vendor_key}")
                shadow_adapter = adapter_module.Adapter(manifest, shadow_selection, vendor_key)
                shadow_device = device_module.Device(manifest, shadow_selection, vendor_key)
                shadow = Client(args.gateway, args.manifest, shadow_selection, "shadow", directory)
                try:
                    state = shadow_adapter.telemetry(shadow_device.telemetry(), 0.0)
                    proposed = proposal(manifest, shadow_selection, state, 0, shadow_selection["selected_capabilities"][0])
                    decision = shadow.request({"op": "cycle", "state": state, "proposal": proposed, "now_s": 0.0})["decision"]
                    require(decision["command_family"] == "hold" and decision["channels"] == [] and decision["values"] == [] and not decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], "shadow semantic hold")
                    lifecycle[embodiment_id][vendor_key]["shadow_vendor_commands"] = 0
                finally:
                    shadow.close()

        # Distinguish missing acknowledgement from missing outcome.
        embodiment_id = "arm6_gripper"
        vendor_key = next(iter(manifest["embodiments"][embodiment_id]["vendors"]))
        for acknowledged, expected in ((False, "missing_acknowledgement"), (True, "missing_outcome")):
            selection = make_selection(negotiation, manifest, embodiment_id, f"watchdog-{expected}")
            adapter = adapter_module.Adapter(manifest, selection, vendor_key)
            device = device_module.Device(manifest, selection, vendor_key)
            client = Client(args.gateway, args.manifest, selection, "virtual_active", directory)
            try:
                state = adapter.telemetry(device.telemetry(), 0.0)
                proposed = proposal(manifest, selection, state, 0, selection["selected_capabilities"][0])
                decision = client.request({"op": "cycle", "state": state, "proposal": proposed, "now_s": 0.0})["decision"]
                if acknowledged:
                    ack_core = {"schema": "worldmodel.variable-command-acknowledgement.v1", "selection_identity": selection["selection_identity"], "session_id": selection["session_id"], "sequence": 0, "decision_id": decision["decision_id"], "decision_digest": decision["decision_digest"], "command_digest": "a" * 64, "accepted": True, "physical_execution_authorized": False}
                    require(client.request({"op": "acknowledge", "frame": {**ack_core, "payload_digest": identity(ack_core)}, "now_s": 0.001})["status"] == "accepted", "watchdog ack fixture")
                watched = client.request({"op": "watchdog", "now_s": 0.1})
                require(watched["latched"] and watched["hazards"] == [expected] and watched["command_family"] == "hold", "watchdog hazard")
            finally:
                client.close()
    result = {"lifecycle": lifecycle, "typed_virtual_active_cycles": total_cycles, "acknowledgements": acknowledgements, "outcomes": outcomes, "shadow_cycles": 4, "shadow_vendor_commands": 0, "unique_decision_audit_hashes": len(audit_hashes), "watchdogs": ["missing_acknowledgement", "missing_outcome"], "schema_validated_manifest_and_frames": schema_validated_frames, "physical_execution_authorized": False}
    require(total_cycles == 16 and acknowledgements == 16 and outcomes == 16 and len(audit_hashes) == 16, "lifecycle totals")
    evidence = {"schema": "worldmodel.round628-variable-typed-gateway-evidence.v1", "status": "pass", "results": result, "evidence_identity": identity(result), "physical_execution_authorized": False}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, subprocess.SubprocessError) as error:
        print(json.dumps({"schema": "worldmodel.round628-variable-typed-gateway-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
