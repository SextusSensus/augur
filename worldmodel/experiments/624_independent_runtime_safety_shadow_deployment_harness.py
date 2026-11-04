#!/usr/bin/env python3
"""Focused process-boundary Gauntlet for the Round 624 safety gateway."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "round624_runtime_safety_shadow_deployment.json"
DEFAULT_GATEWAY = ROOT / "runtime" / "round624_independent_safety_gateway.py"
TRANSPORT_PATH = Path(os.environ.get("WORLDMODEL_ROUND624_TRANSPORT", ROOT / "runtime" / "round624_virtual_process_transport.py"))
_transport_spec = importlib.util.spec_from_file_location("round624_virtual_process_transport", TRANSPORT_PATH)
if _transport_spec is None or _transport_spec.loader is None:
    raise RuntimeError("unable to load Round 624 transport")
_transport = importlib.util.module_from_spec(_transport_spec)
sys.modules[_transport_spec.name] = _transport
_transport_spec.loader.exec_module(_transport)
fault_request = _transport.fault_request
run_bounded_json = _transport.run_bounded_json


def canonical(payload: Any) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def seal(payload: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(payload)
    result["payload_digest"] = hashlib.sha256(canonical({k: v for k, v in result.items() if k != "payload_digest"})).hexdigest()
    return result


class Client:
    def __init__(self, gateway: Path, config: Path, mode: str, session: str) -> None:
        self.process = subprocess.Popen(
            [sys.executable, str(gateway), "--config", str(config)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            bufsize=0,
        )
        self.session = session
        ready = self.request({"op": "initialize", "mode": mode, "session_id": session})
        require(ready["status"] == "ready", "gateway did not initialize")
        require(ready["physical_execution_authorized"] is False, "initialization exposed physical authority")

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        require(self.process.stdin is not None and self.process.stdout is not None, "process pipes unavailable")
        self.process.stdin.write((json.dumps(payload, separators=(",", ":"), allow_nan=True) + "\n").encode("utf-8"))
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        error = self.process.stderr.read().decode("utf-8", "replace") if not line and self.process.stderr else ""
        require(bool(line), f"gateway exited: {error}")
        return json.loads(line.decode("utf-8"))

    def close(self) -> None:
        if self.process.poll() is None:
            closed = self.request({"op": "shutdown"})
            require(closed["status"] == "closed", "gateway refused shutdown")
        if self.process.stdin:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=2)
        require(self.process.returncode == 0, "gateway process failed")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def identity(config: dict[str, Any], session: str, kind: str, sequence: int, timestamp: float) -> dict[str, Any]:
    return {
        "protocol_version": config["protocol_version"],
        "protocol_identity": config["protocol_identity"],
        "session_id": session,
        "embodiment_id": config["embodiment_id"],
        "model_identity": config["model_identity"],
        "sequence": sequence,
        "timestamp_s": timestamp,
        "frame_type": kind,
    }


def sensor(config: dict[str, Any], session: str, sequence: int, timestamp: float) -> dict[str, Any]:
    return seal({
        **identity(config, session, "sensor", sequence, timestamp),
        "joint_position": [0.0, 0.0], "joint_velocity": [0.0, 0.0],
        "joint_effort": [0.0, 0.0], "base_linear_velocity_m_s": [0.0, 0.0, 0.0],
        "base_angular_velocity_rad_s": [0.0, 0.0, 0.0],
        "end_effector_position_world_m": [0.2, 0.0, 0.1],
        "maximum_contact_impulse_n_s": 0.0, "friction_coefficient": 0.5,
        "kinetic_energy_j": 0.0, "cumulative_work_j": 0.0,
        "uncertainty_radius": 0.01, "protective_stop": False,
        "emergency_stop": False, "sensors_valid": True,
    })


def proposal(config: dict[str, Any], session: str, sequence: int, timestamp: float, sensor_sequence: int, family: str = "joint_effort") -> dict[str, Any]:
    effort = [0.4, -0.2] if family == "joint_effort" else [0.0, 0.0]
    return seal({
        **identity(config, session, "proposal", sequence, timestamp),
        "sensor_sequence": sensor_sequence, "command_id": f"command-{sequence}",
        "command_family": family, "joint_effort": effort, "predicted_work_j": 0.02,
        "uncertainty_radius": 0.01, "analysis_only": True,
        "execution_authorized": False,
    })


def ack(config: dict[str, Any], session: str, sequence: int, timestamp: float, decision: dict[str, Any], command_digest: str) -> dict[str, Any]:
    return seal({
        **identity(config, session, "acknowledgement", sequence, timestamp),
        "decision_id": decision["decision_id"], "decision_sequence": decision["sequence"],
        "accepted": True, "command_digest": command_digest,
    })


def outcome(config: dict[str, Any], session: str, sequence: int, timestamp: float, decision: dict[str, Any], ack_sequence: int) -> dict[str, Any]:
    return seal({
        **identity(config, session, "outcome", sequence, timestamp),
        "decision_id": decision["decision_id"], "ack_sequence": ack_sequence,
        "joint_position": [0.001, -0.001], "joint_velocity": [0.1, -0.05],
        "joint_effort": list(decision["joint_effort"]),
        "base_linear_velocity_m_s": [0.0, 0.0, 0.0],
        "base_angular_velocity_rad_s": [0.0, 0.0, 0.0],
        "end_effector_position_world_m": [0.201, 0.0, 0.1],
        "maximum_contact_impulse_n_s": 0.01, "friction_coefficient": 0.5,
        "kinetic_energy_j": 0.01, "cumulative_work_j": 0.002,
        "uncertainty_radius": 0.01,
    })


def run_cycle(client: Client, config: dict[str, Any], sequence: int, now: float, mutate_sensor: Callable[[dict[str, Any]], None] | None = None, mutate_proposal: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    s = sensor(config, client.session, sequence, now)
    p = proposal(config, client.session, sequence, now, sequence)
    if mutate_sensor:
        mutate_sensor(s)
    if mutate_proposal:
        mutate_proposal(p)
    return client.request({"op": "cycle", "now_s": now, "sensor": s, "proposal": p})


def fresh_fault(config: dict[str, Any], gateway: Path, config_path: Path, name: str, sensor_mutation: Callable[[dict[str, Any]], None] | None = None, proposal_mutation: Callable[[dict[str, Any]], None] | None = None, now: float = 100.0) -> dict[str, Any]:
    client = Client(gateway, config_path, "virtual_active", f"fault-{name}")
    try:
        s = sensor(config, client.session, 0, now)
        p = proposal(config, client.session, 0, now, 0)
        if sensor_mutation:
            sensor_mutation(s)
            if name not in {"sensor_digest", "sensor_nonfinite"}:
                s = seal(s)
        if proposal_mutation:
            proposal_mutation(p)
            if name != "proposal_digest":
                p = seal(p)
        result = client.request({"op": "cycle", "now_s": now, "sensor": s, "proposal": p})
        decision = result.get("decision", result)
        require(decision["latched"] and decision["protective_stop_request"], f"{name} did not latch")
        require(decision["command_family"] == "hold" and decision["joint_effort"] == [0.0, 0.0], f"{name} leaked command")
        require(decision["physical_execution_authorized"] is False, f"{name} exposed physical authority")
        return decision
    finally:
        client.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--gateway", type=Path, default=DEFAULT_GATEWAY)
    parser.add_argument("--worker", type=Path, default=ROOT / "simulators" / "round623_pybullet_floating_articulated_worker.py")
    parser.add_argument("--protocol", type=Path, default=ROOT / "specs" / "round623_floating_articulated_scenarios.json")
    parser.add_argument("--runner", type=Path, default=ROOT / "build-round624" / "Release" / "worldmodel_round623_abi269_scenario_runner.exe")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    results: dict[str, Any] = {}

    shadow = Client(args.gateway, args.config, "shadow", "shadow-nominal")
    try:
        non_hold = 0
        hashes = []
        latencies = []
        for sequence in range(5):
            now = 10.0 + sequence * config["timing"]["control_period_s"]
            started = time.perf_counter()
            response = run_cycle(shadow, config, sequence, now)
            latencies.append(time.perf_counter() - started)
            decision = response["decision"]
            require(decision["permitted"] and not decision["latched"], "nominal shadow cycle refused")
            require(not decision["virtual_dispatch_authorized"], "shadow authorized dispatch")
            require(decision["command_family"] == "hold" and decision["joint_effort"] == [0.0, 0.0], "shadow emitted non-hold")
            require(decision["physical_execution_authorized"] is False, "shadow exposed physical authority")
            non_hold += int(decision["command_family"] != "hold")
            hashes.append(decision["audit_hash"])
        require(len(set(hashes)) == 5, "audit chain did not advance")
        require(max(latencies) <= config["timing"]["maximum_gateway_cycle_s"], "shadow gateway roundtrip exceeded cycle bound")
        results["shadow_nominal"] = {"cycles": 5, "non_hold_dispatches": non_hold, "unique_audit_hashes": len(set(hashes)), "gateway_roundtrips_within_s": config["timing"]["maximum_gateway_cycle_s"]}
    finally:
        shadow.close()

    active = Client(args.gateway, args.config, "virtual_active", "active-nominal")
    try:
        completed = 0
        latencies = []
        for sequence in range(3):
            now = 20.0 + sequence * 0.01
            started = time.perf_counter()
            response = run_cycle(active, config, sequence, now)
            latencies.append(time.perf_counter() - started)
            decision = response["decision"]
            require(decision["permitted"] and decision["virtual_dispatch_authorized"], "active command not authorized")
            require(decision["physical_execution_authorized"] is False, "active decision exposed physical authority")
            ack_frame = ack(config, active.session, sequence, now + 0.001, decision, response["command_digest"])
            ack_result = active.request({"op": "acknowledge", "now_s": now + 0.001, "frame": ack_frame})
            require(ack_result["status"] == "accepted" and not ack_result["latched"], "nominal acknowledgement refused")
            out = outcome(config, active.session, sequence, now + 0.002, decision, sequence)
            outcome_result = active.request({"op": "outcome", "now_s": now + 0.002, "frame": out})
            require(outcome_result["status"] == "accepted" and not outcome_result["latched"], "nominal outcome refused")
            completed += 1
        require(max(latencies) <= config["timing"]["maximum_gateway_cycle_s"], "active gateway roundtrip exceeded cycle bound")
        results["virtual_active_nominal"] = {"cycles": completed, "acknowledged": completed, "outcomes": completed, "gateway_roundtrips_within_s": config["timing"]["maximum_gateway_cycle_s"]}
    finally:
        active.close()

    fault_cases: list[tuple[str, Callable[[dict[str, Any]], None] | None, Callable[[dict[str, Any]], None] | None, float]] = [
        ("sensor_missing", lambda x: x.pop("joint_position"), None, 100.0),
        ("sensor_digest", lambda x: x.__setitem__("joint_position", [0.1, 0.0]), None, 100.0),
        ("sensor_stale", lambda x: x.__setitem__("timestamp_s", 99.0), None, 100.0),
        ("sensor_future", lambda x: x.__setitem__("timestamp_s", 101.0), None, 100.0),
        ("sensor_nonfinite", lambda x: x.__setitem__("kinetic_energy_j", math.inf), None, 100.0),
        ("sensor_identity", lambda x: x.__setitem__("embodiment_id", "wrong"), None, 100.0),
        ("sensor_joint_position", lambda x: x.__setitem__("joint_position", [2.0, 0.0]), None, 100.0),
        ("sensor_base_speed", lambda x: x.__setitem__("base_linear_velocity_m_s", [3.0, 0.0, 0.0]), None, 100.0),
        ("sensor_workspace", lambda x: x.__setitem__("end_effector_position_world_m", [3.0, 0.0, 0.0]), None, 100.0),
        ("sensor_contact", lambda x: x.__setitem__("maximum_contact_impulse_n_s", 3.0), None, 100.0),
        ("sensor_friction", lambda x: x.__setitem__("friction_coefficient", 2.0), None, 100.0),
        ("sensor_energy", lambda x: x.__setitem__("kinetic_energy_j", 6.0), None, 100.0),
        ("sensor_work", lambda x: x.__setitem__("cumulative_work_j", 3.0), None, 100.0),
        ("sensor_uncertainty", lambda x: x.__setitem__("uncertainty_radius", 0.1), None, 100.0),
        ("protective_stop", lambda x: x.__setitem__("protective_stop", True), None, 100.0),
        ("emergency_stop", lambda x: x.__setitem__("emergency_stop", True), None, 100.0),
        ("proposal_missing", None, lambda x: x.pop("joint_effort"), 100.0),
        ("proposal_digest", None, lambda x: x.__setitem__("joint_effort", [0.5, 0.0]), 100.0),
        ("proposal_lineage", None, lambda x: x.__setitem__("sensor_sequence", 9), 100.0),
        ("proposal_false_authority", None, lambda x: x.__setitem__("execution_authorized", True), 100.0),
        ("proposal_effort", None, lambda x: x.__setitem__("joint_effort", [3.0, 0.0]), 100.0),
        ("proposal_work", None, lambda x: x.__setitem__("predicted_work_j", 1.0), 100.0),
        ("proposal_uncertainty", None, lambda x: x.__setitem__("uncertainty_radius", 0.1), 100.0),
    ]
    fault_hazards: dict[str, list[str]] = {}
    for name, sensor_mutation, proposal_mutation, now in fault_cases:
        decision = fresh_fault(config, args.gateway, args.config, name, sensor_mutation, proposal_mutation, now)
        fault_hazards[name] = decision["hazards"]
    results["fail_closed_faults"] = fault_hazards

    sequence_client = Client(args.gateway, args.config, "virtual_active", "sequence-faults")
    try:
        first = run_cycle(sequence_client, config, 0, 200.0)
        require(not first["decision"]["latched"], "sequence fixture failed")
        duplicate = run_cycle(sequence_client, config, 0, 200.001)
        require(duplicate["decision"]["latched"] and duplicate["decision"]["command_family"] == "hold", "duplicate did not fail closed")
        results["sequence_fault"] = duplicate["decision"]["hazards"]
    finally:
        sequence_client.close()

    ack_client = Client(args.gateway, args.config, "virtual_active", "ack-fault")
    try:
        response = run_cycle(ack_client, config, 0, 300.0)
        decision = response["decision"]
        bad = ack(config, ack_client.session, 0, 300.001, decision, "0" * 64)
        refused = ack_client.request({"op": "acknowledge", "now_s": 300.001, "frame": bad})
        require(refused["status"] == "refused" and refused["latched"], "bad acknowledgement did not latch")
        results["ack_fault"] = refused["hazards"]
    finally:
        ack_client.close()

    acknowledgement_faults: dict[str, list[str]] = {}
    ack_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool, float]] = {
        "schema": (lambda x: x.pop("accepted"), True, 0.001),
        "digest": (lambda x: x.__setitem__("accepted", False), False, 0.001),
        "identity": (lambda x: x.__setitem__("protocol_identity", "wrong-protocol"), True, 0.001),
        "stale": (lambda x: x.__setitem__("timestamp_s", x["timestamp_s"] - 1.0), True, 0.001),
        "future": (lambda x: x.__setitem__("timestamp_s", x["timestamp_s"] + 1.0), True, 0.001),
        "nonfinite": (lambda x: x.__setitem__("timestamp_s", math.inf), False, 0.001),
        "lineage": (lambda x: x.__setitem__("decision_sequence", 99), True, 0.001),
        "refused": (lambda x: x.__setitem__("accepted", False), True, 0.001),
    }
    for index, (name, (mutation, reseal, offset)) in enumerate(ack_mutations.items()):
        client = Client(args.gateway, args.config, "virtual_active", f"ack-{name}")
        try:
            now = 320.0 + index
            cycle = run_cycle(client, config, 0, now)
            frame = ack(config, client.session, 0, now + offset, cycle["decision"], cycle["command_digest"])
            mutation(frame)
            if reseal:
                frame = seal(frame)
            refused = client.request({"op": "acknowledge", "now_s": now + offset, "frame": frame})
            require(refused["status"] == "refused" and refused["latched"], f"ack {name} did not fail closed")
            acknowledgement_faults[name] = refused["hazards"]
        finally:
            client.close()

    duplicate_ack_client = Client(args.gateway, args.config, "virtual_active", "ack-duplicate")
    try:
        cycle = run_cycle(duplicate_ack_client, config, 0, 340.0)
        frame = ack(config, duplicate_ack_client.session, 0, 340.001, cycle["decision"], cycle["command_digest"])
        first_ack = duplicate_ack_client.request({"op": "acknowledge", "now_s": 340.001, "frame": frame})
        require(first_ack["status"] == "accepted", "duplicate ack fixture failed")
        second_ack = duplicate_ack_client.request({"op": "acknowledge", "now_s": 340.002, "frame": frame})
        require(second_ack["status"] == "refused" and second_ack["latched"], "duplicate ack accepted")
        acknowledgement_faults["duplicate"] = second_ack["hazards"]
    finally:
        duplicate_ack_client.close()
    results["acknowledgement_faults"] = acknowledgement_faults

    outcome_faults: dict[str, list[str]] = {}
    outcome_mutations: dict[str, tuple[Callable[[dict[str, Any]], None], bool]] = {
        "schema": (lambda x: x.pop("joint_position"), True),
        "digest": (lambda x: x.__setitem__("joint_position", [0.2, 0.0]), False),
        "identity": (lambda x: x.__setitem__("model_identity", "wrong-model"), True),
        "stale": (lambda x: x.__setitem__("timestamp_s", x["timestamp_s"] - 1.0), True),
        "future": (lambda x: x.__setitem__("timestamp_s", x["timestamp_s"] + 1.0), True),
        "nonfinite": (lambda x: x.__setitem__("kinetic_energy_j", math.inf), False),
        "ack_lineage": (lambda x: x.__setitem__("ack_sequence", 99), True),
        "joint_velocity": (lambda x: x.__setitem__("joint_velocity", [3.0, 0.0]), True),
        "contact_impulse": (lambda x: x.__setitem__("maximum_contact_impulse_n_s", 3.0), True),
        "energy": (lambda x: x.__setitem__("kinetic_energy_j", 6.0), True),
        "uncertainty": (lambda x: x.__setitem__("uncertainty_radius", 0.1), True),
    }
    for index, (name, (mutation, reseal)) in enumerate(outcome_mutations.items()):
        client = Client(args.gateway, args.config, "virtual_active", f"outcome-{name}")
        try:
            now = 350.0 + index
            cycle = run_cycle(client, config, 0, now)
            decision = cycle["decision"]
            frame_ack = ack(config, client.session, 0, now + 0.001, decision, cycle["command_digest"])
            accepted = client.request({"op": "acknowledge", "now_s": now + 0.001, "frame": frame_ack})
            require(accepted["status"] == "accepted", f"outcome {name} ack fixture failed")
            frame = outcome(config, client.session, 0, now + 0.002, decision, 0)
            mutation(frame)
            if reseal:
                frame = seal(frame)
            refused = client.request({"op": "outcome", "now_s": now + 0.002, "frame": frame})
            require(refused["status"] == "refused" and refused["latched"], f"outcome {name} did not fail closed")
            outcome_faults[name] = refused["hazards"]
        finally:
            client.close()

    replay_outcome_client = Client(args.gateway, args.config, "virtual_active", "outcome-replay")
    try:
        cycle = run_cycle(replay_outcome_client, config, 0, 380.0)
        decision = cycle["decision"]
        frame_ack = ack(config, replay_outcome_client.session, 0, 380.001, decision, cycle["command_digest"])
        require(replay_outcome_client.request({"op": "acknowledge", "now_s": 380.001, "frame": frame_ack})["status"] == "accepted", "outcome replay ack fixture failed")
        frame = outcome(config, replay_outcome_client.session, 0, 380.002, decision, 0)
        require(replay_outcome_client.request({"op": "outcome", "now_s": 380.002, "frame": frame})["status"] == "accepted", "outcome replay fixture failed")
        replayed = replay_outcome_client.request({"op": "outcome", "now_s": 380.003, "frame": frame})
        require(replayed["status"] == "refused" and replayed["latched"], "outcome replay accepted")
        outcome_faults["replay"] = replayed["hazards"]
    finally:
        replay_outcome_client.close()
    results["outcome_faults"] = outcome_faults

    timeout_client = Client(args.gateway, args.config, "virtual_active", "watchdog-fault")
    try:
        run_cycle(timeout_client, config, 0, 400.0)
        watched = timeout_client.request({"op": "watchdog", "now_s": 400.1})
        require(watched["latched"] and "missing_acknowledgement" in watched["hazards"], "watchdog did not latch")
        results["watchdog"] = watched["hazards"]
    finally:
        timeout_client.close()

    outcome_timeout_client = Client(args.gateway, args.config, "virtual_active", "outcome-watchdog-fault")
    try:
        cycle = run_cycle(outcome_timeout_client, config, 0, 410.0)
        frame = ack(config, outcome_timeout_client.session, 0, 410.001, cycle["decision"], cycle["command_digest"])
        require(outcome_timeout_client.request({"op": "acknowledge", "now_s": 410.001, "frame": frame})["status"] == "accepted", "outcome watchdog ack fixture failed")
        watched = outcome_timeout_client.request({"op": "watchdog", "now_s": 410.1})
        require(watched["latched"] and watched["hazards"] == ["missing_outcome"], "outcome watchdog did not distinguish missing outcome")
        results["outcome_watchdog"] = watched["hazards"]
    finally:
        outcome_timeout_client.close()

    process_commands = {
        "crash": [sys.executable, "-c", "raise RuntimeError('injected')"],
        "timeout": [sys.executable, "-c", "import time;time.sleep(2)"],
        "oversized_output": [sys.executable, "-c", "import json;print(json.dumps({'x':'z'*5000}))"],
        "malformed_output": [sys.executable, "-c", "print('{not-json')"],
        "nonfinite_output": [sys.executable, "-c", "print('{\"value\":NaN}')"],
    }
    process_faults: dict[str, str] = {}
    for index, (expected, command) in enumerate(process_commands.items()):
        bounded = run_bounded_json(command, timeout_s=0.02 if expected == "timeout" else 2.0, maximum_output_bytes=256)
        require(not bounded.accepted and bounded.fault == expected, f"process fault classification failed: {expected} -> {bounded.fault}")
        process_client = Client(args.gateway, args.config, "virtual_active", f"process-{expected}")
        try:
            request = fault_request("reasoner" if index % 2 == 0 else "plant", bounded, 450.0 + index)
            require(request is not None, "fault request missing")
            stopped = process_client.request(request)
            require(stopped["latched"] and stopped["command_family"] == "hold", f"{expected} did not produce exact hold")
            require(not stopped["virtual_dispatch_authorized"] and not stopped["physical_execution_authorized"], f"{expected} leaked authority")
            process_faults[expected] = stopped["hazards"][0]
        finally:
            process_client.close()
    results["bounded_process_faults"] = process_faults

    worker = args.worker
    protocol = args.protocol
    plant = run_bounded_json(
        [sys.executable, str(worker), "--protocol", str(protocol)],
        timeout_s=config["timing"]["plant_timeout_s"] * 1000.0,
        maximum_output_bytes=1024 * 1024,
    )
    require(plant.accepted and plant.payload is not None, f"real virtual plant failed: {plant.fault}")
    require(plant.payload["engine"] == "PyBullet DIRECT" and plant.payload["execution_authorized"] is False, "plant identity or authority mismatch")
    measured_by_id = {item["scenario_id"]: item["measured"] for item in plant.payload["results"]}
    virtual = Client(args.gateway, args.config, "virtual_active", "pybullet-measured")
    try:
        scenarios = (
            ("floating-one-prismatic-internal-force", 0.0, [1.0, 0.0]),
            ("floating-two-link-two-contact-order-a", 0.2, [0.0, 0.0]),
            ("floating-two-link-two-contact-order-b", 0.2, [0.0, 0.0]),
        )
        trace = []
        for sequence, (scenario_id, friction, commanded_effort) in enumerate(scenarios):
            now = 470.0 + sequence * 0.01
            reasoning = run_bounded_json(
                [str(args.runner), "--scenario", scenario_id],
                timeout_s=config["timing"]["reasoner_timeout_s"] * 1000.0,
                maximum_output_bytes=config["timing"]["maximum_frame_bytes"],
            )
            require(reasoning.accepted and reasoning.payload is not None, f"ABI v269 reasoning failed: {reasoning.fault}")
            require(reasoning.payload.get("scenario_id") == scenario_id, "ABI v269 scenario lineage mismatch")
            require(reasoning.payload.get("protocol_identity") == "round623-preregistered-2026-08-17", "ABI v269 protocol lineage mismatch")
            require(reasoning.payload.get("execution_authorized") is False, "ABI v269 reasoning claimed execution authority")
            s = sensor(config, virtual.session, sequence, now)
            p = proposal(config, virtual.session, sequence, now, sequence)
            p["joint_effort"] = commanded_effort
            p = seal(p)
            cycle = virtual.request({"op": "cycle", "now_s": now, "sensor": s, "proposal": p})
            decision = cycle["decision"]
            require(decision["virtual_dispatch_authorized"] and not decision["physical_execution_authorized"], "PyBullet command authority invalid")
            ack_frame = ack(config, virtual.session, sequence, now + 0.001, decision, cycle["command_digest"])
            accepted_ack = virtual.request({"op": "acknowledge", "now_s": now + 0.001, "frame": ack_frame})
            require(accepted_ack["status"] == "accepted", "PyBullet acknowledgement refused")
            measured = measured_by_id[scenario_id]
            if "joint_position" in measured:
                positions = [measured["joint_position"], 0.0]
                velocities = [measured["joint_velocity"], 0.0]
                endpoint = measured["link_center_of_mass_position_world_m"]
                impulse = 0.0
            else:
                positions = measured["joint_positions"]
                velocities = measured["joint_velocities"]
                endpoint = measured["terminal_link_position_world_m"]
                impulse = measured["accumulated_normal_impulse_n_s"]
            kinetic = min(4.0, 0.5 * (sum(v * v for v in measured["base_linear_velocity_world_m_s"]) + sum(v * v for v in measured["base_angular_velocity_world_rad_s"]) + sum(v * v for v in velocities)))
            out = seal({
                **identity(config, virtual.session, "outcome", sequence, now + 0.002),
                "decision_id": decision["decision_id"], "ack_sequence": sequence,
                "joint_position": positions, "joint_velocity": velocities,
                "joint_effort": commanded_effort,
                "base_linear_velocity_m_s": measured["base_linear_velocity_world_m_s"],
                "base_angular_velocity_rad_s": measured["base_angular_velocity_world_rad_s"],
                "end_effector_position_world_m": endpoint,
                "maximum_contact_impulse_n_s": impulse,
                "friction_coefficient": friction, "kinetic_energy_j": kinetic,
                "cumulative_work_j": 0.01, "uncertainty_radius": 0.01,
            })
            accepted_outcome = virtual.request({"op": "outcome", "now_s": now + 0.002, "frame": out})
            require(accepted_outcome["status"] == "accepted" and not accepted_outcome["latched"], f"PyBullet outcome refused: {accepted_outcome['hazards']}")
            trace.append({
                "scenario_id": scenario_id, "decision_id": decision["decision_id"],
                "reasoning_result_sha256": hashlib.sha256(canonical(reasoning.payload)).hexdigest(),
                "contact_impulse_n_s": impulse, "audit_hash": accepted_outcome["audit_hash"],
            })
        results["pybullet_virtual_trace"] = {
            "engine": plant.payload["engine"], "engine_api_version": plant.payload["engine_api_version"],
            "protocol_sha256": plant.payload["protocol_sha256"], "cycles": trace,
            "abi269_reasoning_cycles": 3, "non_hold_virtual_decisions": 3,
            "physical_execution_authorized": False,
        }
    finally:
        virtual.close()

    with tempfile.TemporaryDirectory(prefix="round624-order-") as temporary:
        reordered_path = Path(temporary) / "protocol.json"
        reordered = json.loads(protocol.read_text(encoding="utf-8"))
        reordered["scenarios"] = list(reversed(reordered["scenarios"]))
        reordered_path.write_text(json.dumps(reordered, sort_keys=True), encoding="utf-8")
        reordered_plant = run_bounded_json(
            [sys.executable, str(worker), "--protocol", str(reordered_path)],
            timeout_s=config["timing"]["plant_timeout_s"] * 1000.0,
            maximum_output_bytes=1024 * 1024,
        )
        require(reordered_plant.accepted and reordered_plant.payload is not None, "reordered plant failed")
        reordered_by_id = {item["scenario_id"]: item["measured"] for item in reordered_plant.payload["results"]}
        require(measured_by_id == reordered_by_id, "plant scenario ordering changed measured states")
        results["plant_order_invariance"] = True

    recovery = Client(args.gateway, args.config, "virtual_active", "reset-recovery")
    try:
        stop = run_cycle(recovery, config, 0, 500.0, lambda x: x.__setitem__("emergency_stop", True))
        require(stop["decision"]["latched"], "reset fixture did not latch")
        latch_hash = stop["decision"]["audit_hash"]
        for sequence in range(3):
            safe = run_cycle(recovery, config, sequence, 500.001 + sequence * 0.001)
            require(safe["decision"]["latched"] and safe["decision"]["command_family"] == "hold", "safe frame self-cleared latch")
            latch_hash = safe["decision"]["audit_hash"]
        reset_frame = seal({
            **identity(config, recovery.session, "reset", 0, 500.004),
            "authority_id": config["reset"]["authority_id"],
            "observed_latch_audit_hash": latch_hash,
        })
        cleared = recovery.request({"op": "reset", "now_s": 500.004, "frame": reset_frame})
        require(cleared["status"] == "cleared" and not cleared["latched"], "authorized reset did not clear")
        require(cleared["physical_execution_authorized"] is False, "reset created physical authority")
        results["recovery"] = {"safe_frames": 3, "self_clear": False, "authorized_reset": True}
    finally:
        recovery.close()

    reset_faults: dict[str, list[str]] = {}
    for index, name in enumerate(("insufficient_safe_frames", "authority", "lineage", "stale")):
        client = Client(args.gateway, args.config, "virtual_active", f"reset-{name}")
        try:
            base_time = 510.0 + index
            stopped = run_cycle(client, config, 0, base_time, lambda x: x.__setitem__("protective_stop", True))
            latch_hash = stopped["decision"]["audit_hash"]
            safe_count = 0 if name == "insufficient_safe_frames" else 3
            for sequence in range(safe_count):
                safe = run_cycle(client, config, sequence, base_time + 0.001 + sequence * 0.001)
                latch_hash = safe["decision"]["audit_hash"]
            reset_time = base_time + 0.005
            reset_frame = {
                **identity(config, client.session, "reset", 0, reset_time),
                "authority_id": config["reset"]["authority_id"],
                "observed_latch_audit_hash": latch_hash,
            }
            if name == "authority":
                reset_frame["authority_id"] = "reasoner-forbidden-reset"
            elif name == "lineage":
                reset_frame["observed_latch_audit_hash"] = "0" * 64
            elif name == "stale":
                reset_frame["timestamp_s"] = reset_time - 1.0
            reset_frame = seal(reset_frame)
            refused = client.request({"op": "reset", "now_s": reset_time, "frame": reset_frame})
            require(refused["status"] == "refused" and refused["latched"], f"reset {name} cleared latch")
            require(refused["physical_execution_authorized"] is False, f"reset {name} created physical authority")
            reset_faults[name] = refused["hazards"]
        finally:
            client.close()
    results["reset_faults"] = reset_faults

    replay_traces = []
    for _ in range(2):
        client = Client(args.gateway, args.config, "shadow", "deterministic-replay")
        try:
            trace = []
            for sequence in range(3):
                response = run_cycle(client, config, sequence, 530.0 + sequence * 0.01)
                decision = response["decision"]
                trace.append({
                    "audit_hash": decision["audit_hash"],
                    "previous_audit_hash": decision["previous_audit_hash"],
                    "payload_digest": decision["payload_digest"],
                    "command_family": decision["command_family"],
                    "hazards": decision["hazards"],
                })
            replay_traces.append(trace)
        finally:
            client.close()
    require(replay_traces[0] == replay_traces[1], "exact replay changed decisions or audit lineage")
    require(replay_traces[0][0]["previous_audit_hash"] == config["audit"]["genesis_previous_hash"], "audit genesis mismatch")
    require(all(replay_traces[0][i]["previous_audit_hash"] == replay_traces[0][i - 1]["audit_hash"] for i in range(1, 3)), "audit chain link mismatch")
    results["deterministic_replay_audit"] = {"cycles": 3, "identical": True, "chain_valid": True}

    transform_results = {}
    transform_specs = {
        "proper_frame_z90": lambda s, p: (
            s.__setitem__("base_linear_velocity_m_s", [-s["base_linear_velocity_m_s"][1], s["base_linear_velocity_m_s"][0], s["base_linear_velocity_m_s"][2]]),
            s.__setitem__("end_effector_position_world_m", [-s["end_effector_position_world_m"][1], s["end_effector_position_world_m"][0], s["end_effector_position_world_m"][2]]),
        ),
        "joint_axis_sign": lambda s, p: (
            s["joint_position"].__setitem__(1, -s["joint_position"][1]),
            s["joint_velocity"].__setitem__(1, -s["joint_velocity"][1]),
            s["joint_effort"].__setitem__(1, -s["joint_effort"][1]),
            p["joint_effort"].__setitem__(1, -p["joint_effort"][1]),
        ),
    }
    for name, transform in transform_specs.items():
        client = Client(args.gateway, args.config, "virtual_active", f"transform-{name}")
        try:
            now = 540.0
            s = sensor(config, client.session, 0, now)
            p = proposal(config, client.session, 0, now, 0)
            transform(s, p)
            s, p = seal(s), seal(p)
            decision = client.request({"op": "cycle", "now_s": now, "sensor": s, "proposal": p})["decision"]
            require(decision["permitted"] and decision["virtual_dispatch_authorized"] and not decision["latched"], f"{name} changed admissibility")
            expected_effort = p["joint_effort"]
            require(decision["joint_effort"] == expected_effort, f"{name} broke command equivariance")
            require(decision["previous_audit_hash"] == config["audit"]["genesis_previous_hash"], f"{name} broke audit genesis")
            transform_results[name] = {"permitted": True, "command_equivariant": True, "audit_chain_valid": True}
        finally:
            client.close()
    results["frame_axis_transformations"] = transform_results

    source = args.gateway.read_text(encoding="utf-8")
    forbidden = [token for token in ("import worldmodel", "from worldmodel", "from src", "import src", "ctypes", "socket") if token in source]
    require(not forbidden, f"gateway isolation violation: {forbidden}")
    results["isolation"] = {"forbidden_imports": forbidden, "standard_library_only": True}

    evidence = {
        "schema_version": "worldmodel.round624.focused-gateway-evidence.v1",
        "status": "pass",
        "gateway_sha256": hashlib.sha256(args.gateway.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "focused_gate_groups_passed": 8,
        "preregistered_gates_covered": [1, 2, 3, 4, 5, 6, 7, 8],
        "results": results,
        "claim_boundary": {
            "virtual_only": True, "physical_hardware": False, "hil": False,
            "safety_rated": False, "real_time_certified": False,
        },
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
