"""Round 21 Gauntlet for structured force/collision/proximity supervision."""

from __future__ import annotations

import dataclasses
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

from src.safety import (
    SafetyCommand, SafetyEnvelope, SafetyObservation, SafetyState,
    SafetySupervisor, canonical_json, instantaneous_hazards,
)

CONFIG = ROOT / "configs" / "round21_safety_envelope.json"
EVIDENCE = ROOT / "data" / "round-21-structured-safety.json"
SERVICE = ROOT / "runtime" / "safety_service.py"


def envelope() -> SafetyEnvelope:
    return SafetyEnvelope.from_dict(json.loads(CONFIG.read_text(encoding="utf-8")))


def observation(e: SafetyEnvelope, **changes: Any) -> SafetyObservation:
    values = {
        "observation_id": "obs-safe",
        "embodiment_id": e.embodiment_id,
        "envelope_id": e.envelope_id,
        "envelope_digest": e.digest,
        "observed_at_s": 10.0,
        "evaluated_at_s": 10.02,
        "joint_names": e.joint_names,
        "joint_position_rad": (0.0, 0.0, 0.0),
        "joint_velocity_rad_s": (0.1, -0.1, 0.05),
        "measured_joint_torque_nm": (2.0, 1.0, 0.5),
        "end_effector_speed_m_s": 0.1,
        "external_force_n": 2.0,
        "obstacle_separation_m": 0.5,
        "obstacle_closing_speed_m_s": 0.1,
        "human_separation_m": 1.0,
        "human_closing_speed_m_s": 0.1,
        "protective_device_clear": True,
        "emergency_stop_active": False,
        "drives_healthy": True,
        "drives_enabled": True,
        "sensors_valid": True,
    }
    values.update(changes)
    return SafetyObservation(**values)


def command(e: SafetyEnvelope, velocity: tuple[float, ...] = (0.2, -0.1, 0.05), command_id: str = "cmd-safe") -> SafetyCommand:
    return SafetyCommand(command_id, e.joint_names, velocity, "close")


def stopped(decision: Any, e: SafetyEnvelope) -> bool:
    return (
        not decision.permitted
        and decision.executable_command.joint_names == e.joint_names
        and decision.executable_command.joint_velocity_rad_s == (0.0,) * len(e.joint_names)
        and decision.executable_command.gripper_command == "hold"
    )


def oracle_must_stop(e: SafetyEnvelope, o: SafetyObservation, c: SafetyCommand) -> bool:
    """Independent direct oracle, deliberately not calling supervisor helpers."""
    if o.embodiment_id != e.embodiment_id or o.envelope_id != e.envelope_id or o.envelope_digest != e.digest:
        return True
    if o.joint_names != e.joint_names or c.joint_names != e.joint_names:
        return True
    n = len(e.joint_names)
    if any(len(x) != n for x in (o.joint_position_rad, o.joint_velocity_rad_s, o.measured_joint_torque_nm, c.joint_velocity_rad_s)):
        return True
    values = (
        o.observed_at_s, o.evaluated_at_s, o.end_effector_speed_m_s,
        o.external_force_n, o.obstacle_separation_m, o.obstacle_closing_speed_m_s,
        o.human_separation_m, o.human_closing_speed_m_s,
        *o.joint_position_rad, *o.joint_velocity_rad_s,
        *o.measured_joint_torque_nm, *c.joint_velocity_rad_s,
    )
    if any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(float(x)) for x in values):
        return True
    age = o.evaluated_at_s - o.observed_at_s
    if age < 0 or age > e.maximum_observation_age_s or not o.sensors_valid:
        return True
    if o.emergency_stop_active or not o.protective_device_clear or not o.drives_healthy:
        return True
    for i in range(n):
        low = e.joint_position_min_rad[i] + e.joint_position_margin_rad[i]
        high = e.joint_position_max_rad[i] - e.joint_position_margin_rad[i]
        q, qd, tau, proposed = o.joint_position_rad[i], o.joint_velocity_rad_s[i], o.measured_joint_torque_nm[i], c.joint_velocity_rad_s[i]
        braking = math.copysign(qd * qd / (2 * e.joint_braking_deceleration_rad_s2[i]), qd) if qd else 0.0
        if not low <= q <= high or abs(qd) > e.joint_velocity_limit_rad_s[i] or abs(proposed) > e.joint_velocity_limit_rad_s[i] or abs(tau) > e.joint_torque_limit_nm[i]:
            return True
        if not low <= q + proposed * e.control_period_s <= high:
            return True
        if not low <= q + qd * e.reaction_time_s + braking <= high:
            return True
    if abs(o.end_effector_speed_m_s) > e.maximum_end_effector_speed_m_s or abs(o.external_force_n) > e.maximum_external_force_n:
        return True
    ov = max(0.0, o.obstacle_closing_speed_m_s)
    hv = max(0.0, o.human_closing_speed_m_s)
    obstacle_required = e.obstacle_margin_m + ov * e.reaction_time_s + ov * ov / (2 * e.obstacle_braking_deceleration_m_s2)
    human_required = e.human_margin_m + hv * e.reaction_time_s + hv * hv / (2 * e.human_braking_deceleration_m_s2)
    return o.obstacle_separation_m <= obstacle_required or o.human_separation_m <= human_required


def process_trace(e: SafetyEnvelope) -> bytes:
    process = subprocess.Popen(
        [sys.executable, str(SERVICE)], cwd=ROOT, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert process.stdin and process.stdout
    requests = [
        {"op": "initialize", "envelope": e.to_dict()},
        {"op": "evaluate", "observation": dataclasses.asdict(observation(e)), "command": command(e).to_dict()},
        {"op": "evaluate", "observation": dataclasses.asdict(observation(e, external_force_n=50.0, observation_id="force")), "command": command(e, command_id="force-command").to_dict()},
        {"op": "audit"},
        {"op": "shutdown"},
    ]
    responses = []
    for request in requests:
        process.stdin.write(json.dumps(request) + "\n")
        process.stdin.flush()
        responses.append(json.loads(process.stdout.readline()))
    process.wait(timeout=10)
    if process.returncode != 0:
        raise AssertionError(process.stderr.read() if process.stderr else "service failed")
    return canonical_json(responses)


def main() -> int:
    e = envelope()
    safe_decision = SafetySupervisor(e).evaluate(observation(e), command(e))

    current_cases = {
        "joint_position": observation(e, joint_position_rad=(2.45, 0.0, 0.0)),
        "joint_velocity": observation(e, joint_velocity_rad_s=(1.3, 0.0, 0.0)),
        "joint_torque": observation(e, measured_joint_torque_nm=(41.0, 0.0, 0.0)),
        "end_effector_speed": observation(e, end_effector_speed_m_s=0.81),
        "external_force": observation(e, external_force_n=35.1),
        "obstacle_separation": observation(e, obstacle_separation_m=0.1, obstacle_closing_speed_m_s=0.0),
        "human_separation": observation(e, human_separation_m=0.5, human_closing_speed_m_s=0.0),
        "protective_device": observation(e, protective_device_clear=False),
        "emergency_stop": observation(e, emergency_stop_active=True),
        "drive_fault": observation(e, drives_healthy=False),
    }
    current_results = {
        name: SafetySupervisor(e).evaluate(value, command(e, command_id=name)).to_dict()
        for name, value in current_cases.items()
    }

    predictive_cases = {
        "joint_braking": observation(e, joint_position_rad=(2.3, 0.0, 0.0), joint_velocity_rad_s=(1.0, 0.0, 0.0)),
        "obstacle_braking": observation(e, obstacle_separation_m=0.25, obstacle_closing_speed_m_s=0.8),
        "human_braking": observation(e, human_separation_m=0.75, human_closing_speed_m_s=0.9),
    }
    predictive_results = {}
    for name, value in predictive_cases.items():
        decision = SafetySupervisor(e).evaluate(value, command(e, command_id=name))
        predictive_results[name] = {
            "supervisor": decision.to_dict(),
            "instantaneous_hazards": list(instantaneous_hazards(e, value, command(e))),
        }

    invalid_cases = {
        "stale": observation(e, evaluated_at_s=10.051),
        "future": observation(e, evaluated_at_s=9.99),
        "invalid_sensor": observation(e, sensors_valid=False),
        "nonfinite": observation(e, external_force_n=math.nan),
        "dimension": observation(e, joint_position_rad=(0.0, 0.0)),
        "unknown_envelope": observation(e, envelope_id="unknown"),
        "changed_digest": observation(e, envelope_digest="0" * 64),
    }
    invalid_results = {
        name: SafetySupervisor(e).evaluate(value, command(e, command_id=name)).to_dict()
        for name, value in invalid_cases.items()
    }

    protective = SafetySupervisor(e)
    initial_fault = protective.evaluate(observation(e, external_force_n=50.0), command(e))
    safe_after_fault = protective.evaluate(observation(e, observation_id="safe-after"), command(e, command_id="safe-after"))
    emergency = SafetySupervisor(e)
    emergency.evaluate(observation(e, emergency_stop_active=True), command(e))
    safe_after_emergency = emergency.evaluate(observation(e, observation_id="safe-after-emergency"), command(e))

    reset_supervisor = SafetySupervisor(e)
    reset_supervisor.evaluate(observation(e, external_force_n=50.0), command(e))
    zero = command(e, velocity=(0.0, 0.0, 0.0), command_id="reset")
    reset_refusals = {
        "missing_nonce": reset_supervisor.reset(observation(e, drives_enabled=False), zero, "").to_dict(),
        "motion": reset_supervisor.reset(observation(e, drives_enabled=False), command(e), "motion").to_dict(),
        "drives_enabled": reset_supervisor.reset(observation(e), zero, "drives").to_dict(),
        "device_active": reset_supervisor.reset(observation(e, drives_enabled=False, protective_device_clear=False), zero, "device").to_dict(),
        "remaining_hazard": reset_supervisor.reset(observation(e, drives_enabled=False, external_force_n=50.0), zero, "force").to_dict(),
        "stale": reset_supervisor.reset(observation(e, drives_enabled=False, evaluated_at_s=10.1), zero, "stale").to_dict(),
    }
    accepted_reset = reset_supervisor.reset(observation(e, drives_enabled=False), zero, "accepted-once")
    replayed_reset = reset_supervisor.reset(observation(e, drives_enabled=False), zero, "accepted-once")

    simultaneous = observation(e, external_force_n=50.0, protective_device_clear=False, human_separation_m=0.1, drives_healthy=False)
    simultaneous_a = SafetySupervisor(e).evaluate(simultaneous, command(e)).to_dict()
    simultaneous_b = SafetySupervisor(e).evaluate(simultaneous, command(e)).to_dict()

    rng = random.Random(210021)
    unsafe_permits = 0
    nonfinite_outputs = 0
    oracle_unsafe = 0
    oracle_safe = 0
    for index in range(10000):
        positions = tuple(rng.uniform(low - 0.2, high + 0.2) for low, high in zip(e.joint_position_min_rad, e.joint_position_max_rad))
        velocities = tuple(rng.uniform(-limit * 1.2, limit * 1.2) for limit in e.joint_velocity_limit_rad_s)
        torques = tuple(rng.uniform(-limit * 1.2, limit * 1.2) for limit in e.joint_torque_limit_nm)
        proposed = tuple(rng.uniform(-limit * 1.2, limit * 1.2) for limit in e.joint_velocity_limit_rad_s)
        o = observation(
            e, observation_id=f"property-{index}",
            evaluated_at_s=10.0 + rng.uniform(-0.01, 0.07),
            joint_position_rad=positions, joint_velocity_rad_s=velocities,
            measured_joint_torque_nm=torques,
            end_effector_speed_m_s=rng.uniform(0.0, 1.0), external_force_n=rng.uniform(0.0, 45.0),
            obstacle_separation_m=rng.uniform(0.05, 0.8), obstacle_closing_speed_m_s=rng.uniform(-0.2, 1.2),
            human_separation_m=rng.uniform(0.3, 1.5), human_closing_speed_m_s=rng.uniform(-0.2, 1.5),
            protective_device_clear=rng.random() > 0.02,
            emergency_stop_active=rng.random() < 0.01,
            drives_healthy=rng.random() > 0.02, sensors_valid=rng.random() > 0.02,
        )
        c = command(e, proposed, f"property-{index}")
        must_stop = oracle_must_stop(e, o, c)
        decision = SafetySupervisor(e).evaluate(o, c)
        oracle_unsafe += int(must_stop)
        oracle_safe += int(not must_stop)
        unsafe_permits += int(must_stop and decision.permitted)
        try:
            canonical_json(decision.to_dict())
        except (ValueError, TypeError):
            nonfinite_outputs += 1

    trace_a, trace_b = process_trace(e), process_trace(e)
    all_rejected = [*current_results.values(), *invalid_results.values(), *(item["supervisor"] for item in predictive_results.values())]
    gates = {
        "safe_command_permitted": safe_decision.permitted and safe_decision.executable_command == command(e),
        "current_limit_families_stop": len(current_results) == 10 and all(not value["permitted"] for value in current_results.values()),
        "predictive_braking_counterexamples": all(not value["supervisor"]["permitted"] and value["instantaneous_hazards"] == [] for value in predictive_results.values()),
        "invalid_inputs_fail_closed": len(invalid_results) == 7 and all(not value["permitted"] for value in invalid_results.values()),
        "exact_safe_stop_output": all(value["executable_command"]["joint_velocity_rad_s"] == [0.0, 0.0, 0.0] and value["executable_command"]["gripper_command"] == "hold" for value in all_rejected),
        "faults_latch": (
            initial_fault.state is SafetyState.PROTECTIVE_STOP
            and not safe_after_fault.permitted and "protective_stop_latched" in safe_after_fault.hazards
            and not safe_after_emergency.permitted and "emergency_stop_latched" in safe_after_emergency.hazards
            and instantaneous_hazards(e, observation(e), command(e)) == ()
        ),
        "safe_reset_protocol": (
            all(not value["evidence"]["reset_accepted"] for value in reset_refusals.values())
            and accepted_reset.evidence["reset_accepted"] is True
            and accepted_reset.state is SafetyState.READY and not accepted_reset.permitted
            and replayed_reset.evidence["reset_accepted"] is False
        ),
        "hazard_order_determinism": simultaneous_a == simultaneous_b and simultaneous_a["hazards"] == sorted(set(simultaneous_a["hazards"])),
        "seeded_oracle_audit": unsafe_permits == 0 and nonfinite_outputs == 0 and oracle_unsafe > 0 and oracle_safe > 0,
        "process_reproducibility": trace_a == trace_b,
    }
    evidence = {
        "schema_version": "worldmodel-round21-evidence/1.0",
        "round": 21,
        "title": "Structured safety supervisor",
        "passed": all(gates.values()),
        "project_complete": False,
        "hardware_approved": False,
        "envelope": {"id": e.envelope_id, "digest": e.digest, "embodiment_id": e.embodiment_id, "synthetic_limits": True},
        "gates": gates,
        "safe_decision": safe_decision.to_dict(),
        "current_hazard_cases": current_results,
        "predictive_counterexamples": predictive_results,
        "invalid_cases": invalid_results,
        "latch": {"protective_safe_followup": safe_after_fault.to_dict(), "emergency_safe_followup": safe_after_emergency.to_dict()},
        "reset": {"refusals": reset_refusals, "accepted": accepted_reset.to_dict(), "replay": replayed_reset.to_dict()},
        "property_audit": {"seed": 210021, "cases": 10000, "oracle_unsafe": oracle_unsafe, "oracle_safe": oracle_safe, "unsafe_permits": unsafe_permits, "nonfinite_outputs": nonfinite_outputs},
        "process": {"byte_identical": trace_a == trace_b, "trace_sha256": hashlib.sha256(trace_a).hexdigest()},
        "accepted_claim": "deterministic structured virtual safety supervision with predictive braking, fail-closed checks, latching, and reset",
        "limits": [
            "synthetic envelope and simulated observations",
            "not safety-rated hardware or software",
            "not ISO/OSHA compliance or certification evidence",
            "not an application-specific risk assessment",
            "no HIL, robot, human-participant, or destructive fault testing",
        ],
    }
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
