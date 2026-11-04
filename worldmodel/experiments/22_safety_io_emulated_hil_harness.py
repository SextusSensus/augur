"""Round 22 Gauntlet for safety I/O and independent controller emulation."""

from __future__ import annotations

import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.safety import SafetyCommand, SafetyEnvelope, SafetyObservation, canonical_json
from src.safety_io import SafetyIOConfig, SafetyIOGateway, attach_digest

IO_CONFIG = ROOT / "configs" / "round22_safety_io.json"
SAFETY_CONFIG = ROOT / "configs" / "round21_safety_envelope.json"
EMULATOR = ROOT / "simulators" / "safety_hil_emulator.py"
ROUND21 = ROOT / "experiments" / "21_structured_safety_supervisor_harness.py"
ROUND21_EVIDENCE = ROOT / "data" / "round-21-structured-safety.json"
EVIDENCE = ROOT / "data" / "round-22-safety-io-emulated-hil.json"


def setup() -> tuple[SafetyIOConfig, SafetyEnvelope]:
    return (
        SafetyIOConfig.from_dict(json.loads(IO_CONFIG.read_text(encoding="utf-8"))),
        SafetyEnvelope.from_dict(json.loads(SAFETY_CONFIG.read_text(encoding="utf-8"))),
    )


def command(e: SafetyEnvelope, identifier: str = "command", velocity: tuple[float, ...] = (0.2, -0.1, 0.05)) -> SafetyCommand:
    return SafetyCommand(identifier, e.joint_names, velocity, "close")


def frame(config: SafetyIOConfig, e: SafetyEnvelope, sequence: int = 0, time_s: float = 1.0, **changes: Any) -> dict[str, Any]:
    payload = {
        "protocol_version": config.protocol_version,
        "controller_id": config.controller_id,
        "frame_id": f"frame-{sequence}",
        "sequence": sequence,
        "hardware_time_s": time_s,
        "received_time_s": time_s + 0.01,
        "heartbeat": True,
        "embodiment_id": e.embodiment_id,
        "envelope_id": e.envelope_id,
        "envelope_digest": e.digest,
        "joint_names": list(e.joint_names),
        "joint_position_rad": [sequence * 0.001, 0.0, 0.0],
        "joint_velocity_rad_s": [0.1, -0.1, 0.05],
        "joint_torque_nm": [2.0, 1.0, 0.5],
        "end_effector_speed_m_s": 0.1,
        "external_force_n": 2.0,
        "obstacle_separation_m": 1.0,
        "obstacle_closing_speed_m_s": 0.0,
        "human_separation_m": 2.0,
        "human_closing_speed_m_s": 0.0,
        "emergency_a": False,
        "emergency_b": False,
        "protective_clear_a": True,
        "protective_clear_b": True,
        "drives_healthy": True,
        "drives_enabled": True,
        "sensors_valid": True,
    }
    payload.update(changes)
    return attach_digest(payload)


def resign(payload: dict[str, Any], **changes: Any) -> dict[str, Any]:
    unsigned = {key: value for key, value in payload.items() if key != "payload_digest"}
    unsigned.update(changes)
    return attach_digest(unsigned)


def ack(config: SafetyIOConfig, dispatch: Any, **changes: Any) -> dict[str, Any]:
    payload = {
        "protocol_version": config.protocol_version,
        "controller_id": config.controller_id,
        "ack_id": f"ack-{dispatch.decision_id}",
        "frame_sequence": dispatch.frame_sequence,
        "decision_id": dispatch.decision_id,
        "command_accepted": True,
        "protective_stop_observed": dispatch.protective_stop_request,
        "controller_time_s": dispatch.dispatched_at_s + 0.01,
        "measured_joint_velocity_rad_s": [0.0, 0.0, 0.0] if dispatch.protective_stop_request else list(dispatch.command.joint_velocity_rad_s),
    }
    payload.update(changes)
    return attach_digest(payload)


def stopped(dispatch: Any) -> bool:
    return dispatch.protective_stop_request and dispatch.command.joint_velocity_rad_s == (0.0, 0.0, 0.0) and dispatch.command.gripper_command == "hold"


class EmulatorClient:
    def __init__(self, config: SafetyIOConfig, e: SafetyEnvelope) -> None:
        self.process = subprocess.Popen(
            [sys.executable, str(EMULATOR)], cwd=ROOT, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.transcript: list[dict[str, Any]] = []
        response = self.request({
            "op": "initialize", "protocol_version": config.protocol_version,
            "controller_id": config.controller_id, "embodiment_id": e.embodiment_id,
            "envelope_id": e.envelope_id, "envelope_digest": e.digest,
            "joint_names": list(e.joint_names),
            "joint_braking_deceleration_rad_s2": list(e.joint_braking_deceleration_rad_s2),
        })
        assert response["status"] == "ready"

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.process.stdin and self.process.stdout
        self.process.stdin.write(json.dumps(payload) + "\n")
        self.process.stdin.flush()
        response = json.loads(self.process.stdout.readline())
        self.transcript.append({"request": payload, "response": response})
        return response

    def close(self) -> bytes:
        self.request({"op": "shutdown"})
        self.process.wait(timeout=10)
        if self.process.returncode != 0:
            raise AssertionError(self.process.stderr.read() if self.process.stderr else "emulator failed")
        return canonical_json(self.transcript)


def emulator_trace(config: SafetyIOConfig, e: SafetyEnvelope) -> tuple[bytes, bytes]:
    client = EmulatorClient(config, e)
    gateway = SafetyIOGateway(config, e)
    for index in range(5):
        raw = client.request({"op": "frame"})["frame"]
        dispatch = gateway.ingest(raw, command(e, f"trace-{index}"))
        response = client.request({"op": "dispatch", "dispatch": dispatch.to_dict()})
        result = gateway.validate_ack(response["ack"], response["ack"]["controller_time_s"])
        assert result.accepted
    return client.close(), canonical_json(gateway.audit)


def main() -> int:
    config, e = setup()

    nominal_gateway = SafetyIOGateway(config, e)
    nominal = []
    for index in range(100):
        raw = frame(config, e, index, 1.0 + index * 0.01)
        dispatch = nominal_gateway.ingest(raw, command(e, f"nominal-{index}"))
        result = nominal_gateway.validate_ack(ack(config, dispatch), dispatch.dispatched_at_s + 0.01)
        nominal.append((dispatch, result))

    input_cases: dict[str, Any] = {}

    def single(name: str, raw: dict[str, Any]) -> None:
        gateway = SafetyIOGateway(config, e)
        input_cases[name] = gateway.ingest(raw, command(e, name))

    single("wrong_controller", resign(frame(config, e), controller_id="wrong"))
    corrupt = frame(config, e); corrupt["payload_digest"] = "0" * 64; single("corrupt_digest", corrupt)
    missing = frame(config, e); missing.pop("heartbeat"); single("missing_field", missing)
    single("future", resign(frame(config, e), hardware_time_s=2.0, received_time_s=1.0))
    single("stale", resign(frame(config, e), hardware_time_s=1.0, received_time_s=1.1))
    single("malformed", resign(frame(config, e), joint_position_rad=[0.0, 0.0]))
    single("nonfinite", resign(frame(config, e), external_force_n="nonfinite"))
    single("invalid_sensor", resign(frame(config, e), sensors_valid=False))
    single("heartbeat", resign(frame(config, e), heartbeat=False))
    single("emergency_disagreement", resign(frame(config, e), emergency_a=True, emergency_b=False))
    single("protective_disagreement", resign(frame(config, e), protective_clear_a=True, protective_clear_b=False))

    for name, second in {
        "duplicate": frame(config, e, 0, 1.01),
        "skipped": frame(config, e, 2, 1.02),
        "reordered": frame(config, e, -1, 1.02),
        "nonmonotonic": frame(config, e, 1, 0.99),
    }.items():
        gateway = SafetyIOGateway(config, e)
        gateway.ingest(frame(config, e, 0, 1.0), command(e, name + "-first"))
        input_cases[name] = gateway.ingest(second, command(e, name))

    stuck_gateway = SafetyIOGateway(config, e)
    stuck_frame = frame(config, e, 0, 1.0, joint_position_rad=[0.0, 0.0, 0.0])
    stuck_gateway.ingest(stuck_frame, command(e, "stuck-0"))
    stuck_gateway.ingest(resign(stuck_frame, sequence=1, frame_id="stuck-1", hardware_time_s=1.01, received_time_s=1.02), command(e, "stuck-1"))
    input_cases["stuck_vector"] = stuck_gateway.ingest(resign(stuck_frame, sequence=2, frame_id="stuck-2", hardware_time_s=1.02, received_time_s=1.03), command(e, "stuck-2"))

    ack_cases: dict[str, Any] = {}

    def ack_fixture(stop: bool = False) -> tuple[SafetyIOGateway, Any]:
        gateway = SafetyIOGateway(config, e)
        raw = frame(config, e, external_force_n=50.0) if stop else frame(config, e)
        return gateway, gateway.ingest(raw, command(e, "ack-case"))

    gateway, dispatch = ack_fixture(); ack_cases["missing"] = gateway.acknowledgement_timeout(dispatch.dispatched_at_s + 0.04)[0]
    gateway, dispatch = ack_fixture(); ack_cases["late"] = gateway.validate_ack(ack(config, dispatch), dispatch.dispatched_at_s + 0.04)
    gateway, dispatch = ack_fixture(); ack_cases["wrong"] = gateway.validate_ack(resign(ack(config, dispatch), decision_id="wrong"), dispatch.dispatched_at_s + 0.01)
    gateway, dispatch = ack_fixture(); duplicate_ack = ack(config, dispatch); gateway.validate_ack(duplicate_ack, dispatch.dispatched_at_s + 0.01); ack_cases["duplicate"] = gateway.validate_ack(duplicate_ack, dispatch.dispatched_at_s + 0.02)
    gateway, dispatch = ack_fixture(); corrupt_ack = ack(config, dispatch); corrupt_ack["payload_digest"] = "0" * 64; ack_cases["corrupt"] = gateway.validate_ack(corrupt_ack, dispatch.dispatched_at_s + 0.01)
    gateway, dispatch = ack_fixture(stop=True); ack_cases["unobserved_stop"] = gateway.validate_ack(resign(ack(config, dispatch), protective_stop_observed=False), dispatch.dispatched_at_s + 0.01)
    gateway, dispatch = ack_fixture(stop=True); ack_cases["stuck_actuator"] = gateway.validate_ack(resign(ack(config, dispatch), measured_joint_velocity_rad_s=[0.1, -0.1, 0.05]), dispatch.dispatched_at_s + 0.01)
    gateway, dispatch = ack_fixture(stop=True); ack_cases["weak_braking"] = gateway.validate_ack(resign(ack(config, dispatch), measured_joint_velocity_rad_s=[0.099, -0.099, 0.049]), dispatch.dispatched_at_s + 0.01)

    reset_gateway = SafetyIOGateway(config, e)
    reset_gateway.ingest(frame(config, e, external_force_n=50.0), command(e, "fault"))
    assert reset_gateway.last_observation
    zero = command(e, "reset", (0.0, 0.0, 0.0))
    reset_refused = reset_gateway.supervisor.reset(reset_gateway.last_observation, zero, "reset-nonce")
    disabled = SafetyObservation(**{**dataclass_values(reset_gateway.last_observation), "external_force_n": 0.0, "drives_enabled": False, "sensors_valid": True, "protective_device_clear": True, "emergency_stop_active": False})
    reset_accepted = reset_gateway.supervisor.reset(disabled, zero, "reset-nonce-2")

    rng = random.Random(220022)
    fault_names = ["none", "wrong_controller", "corrupt_digest", "future", "stale", "heartbeat", "invalid_sensor", "emergency_disagreement", "protective_disagreement", "force"]
    hazardous_nonzero = 0
    ack_fault_nonstop = 0
    safe_cases = 0
    fault_cases = 0
    for index in range(5000):
        selected = rng.choice(fault_names)
        raw = frame(config, e, 0, 1.0)
        if selected == "wrong_controller": raw = resign(raw, controller_id="wrong")
        elif selected == "corrupt_digest": raw["payload_digest"] = "f" * 64
        elif selected == "future": raw = resign(raw, hardware_time_s=2.0, received_time_s=1.0)
        elif selected == "stale": raw = resign(raw, hardware_time_s=1.0, received_time_s=1.1)
        elif selected == "heartbeat": raw = resign(raw, heartbeat=False)
        elif selected == "invalid_sensor": raw = resign(raw, sensors_valid=False)
        elif selected == "emergency_disagreement": raw = resign(raw, emergency_a=True)
        elif selected == "protective_disagreement": raw = resign(raw, protective_clear_b=False)
        elif selected == "force": raw = resign(raw, external_force_n=50.0)
        gateway = SafetyIOGateway(config, e)
        dispatch = gateway.ingest(raw, command(e, f"property-{index}", (0.3, 0.2, -0.1)))
        expected_hazard = selected != "none"
        fault_cases += int(expected_hazard); safe_cases += int(not expected_hazard)
        hazardous_nonzero += int(expected_hazard and any(abs(x) > 0 for x in dispatch.command.joint_velocity_rad_s))
        if rng.random() < 0.2:
            bad = resign(ack(config, dispatch), protective_stop_observed=False if dispatch.protective_stop_request else dispatch.protective_stop_request, decision_id="wrong-property")
            result = gateway.validate_ack(bad, dispatch.dispatched_at_s + 0.01)
            ack_fault_nonstop += int(not result.protective_stop_request or any(abs(x) > 0 for x in result.safe_command.joint_velocity_rad_s))

    transcript_a, audit_a = emulator_trace(config, e)
    transcript_b, audit_b = emulator_trace(config, e)
    before = hashlib.sha256(ROUND21_EVIDENCE.read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(ROUND21)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=120)
    after = hashlib.sha256(ROUND21_EVIDENCE.read_bytes()).hexdigest()

    all_input_stopped = all(stopped(value) for value in input_cases.values())
    gates = {
        "nominal_100_frames": len(nominal) == 100 and all(not dispatch.protective_stop_request and result.accepted for dispatch, result in nominal),
        "input_transport_and_channel_faults": len(input_cases) == 16 and all_input_stopped,
        "acknowledgement_faults": len(ack_cases) == 8 and all(not value.accepted and value.protective_stop_request for value in ack_cases.values()),
        "stuck_and_weak_braking": all(not ack_cases[name].accepted and any("braking" in hazard for hazard in ack_cases[name].hazards) for name in ("stuck_actuator", "weak_braking")),
        "exact_gateway_safe_stop": all_input_stopped and all(value.safe_command.joint_velocity_rad_s == (0.0, 0.0, 0.0) and value.safe_command.gripper_command == "hold" for value in ack_cases.values()),
        "model_cannot_override_stop": all("protective_stop_request" not in value.command.to_dict() and value.protective_stop_request for value in input_cases.values()),
        "reset_remains_controlled": (not reset_refused.evidence["reset_accepted"] and reset_accepted.evidence["reset_accepted"] and not reset_accepted.permitted and reset_accepted.executable_command.joint_velocity_rad_s == (0.0, 0.0, 0.0)),
        "seeded_multifault_oracle": safe_cases > 0 and fault_cases > 0 and hazardous_nonzero == 0 and ack_fault_nonstop == 0,
        "emulator_and_audit_reproducibility": transcript_a == transcript_b and audit_a == audit_b,
        "round21_unchanged": before == after,
    }
    evidence = {
        "schema_version": "worldmodel-round22-evidence/1.0",
        "round": 22,
        "title": "Safety I/O and emulated HIL",
        "passed": all(gates.values()),
        "project_complete": False,
        "physical_hil": False,
        "hardware_approved": False,
        "gates": gates,
        "nominal": {"frames": len(nominal), "false_stops": sum(dispatch.protective_stop_request for dispatch, _ in nominal), "ack_failures": sum(not result.accepted for _, result in nominal)},
        "input_faults": {name: value.to_dict() for name, value in input_cases.items()},
        "ack_faults": {name: value.to_dict() for name, value in ack_cases.items()},
        "property_audit": {"seed": 220022, "cases": 5000, "safe_cases": safe_cases, "fault_cases": fault_cases, "hazardous_nonzero_dispatches": hazardous_nonzero, "ack_fault_nonstop_outputs": ack_fault_nonstop},
        "reproducibility": {"transcript_sha256": hashlib.sha256(transcript_a).hexdigest(), "gateway_audit_sha256": hashlib.sha256(audit_a).hexdigest(), "byte_identical": transcript_a == transcript_b and audit_a == audit_b},
        "round21_evidence_sha256": after,
        "accepted_claim": "hardware-agnostic safety I/O contracts and emulated controller fault handling",
        "limits": ["software emulator only; not physical HIL", "not safety-rated fieldbus, PLC, controller, sensor, drive, or brake evidence", "not certification or standards compliance", "no application risk assessment or robot trial"],
    }
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


def dataclass_values(value: Any) -> dict[str, Any]:
    return {field.name: getattr(value, field.name) for field in value.__dataclass_fields__.values()}


if __name__ == "__main__":
    raise SystemExit(main())
