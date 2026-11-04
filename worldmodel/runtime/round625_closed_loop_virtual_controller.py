#!/usr/bin/env python3
"""Persistent ABI-v269 -> safety gateway -> PyBullet virtual control episode."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Mapping[str, Any], excluded: tuple[str, ...] = ()) -> str:
    return hashlib.sha256(canonical({key: item for key, item in value.items() if key not in excluded})).hexdigest()


def seal(value: Mapping[str, Any]) -> dict[str, Any]:
    result = json.loads(json.dumps(value, allow_nan=False))
    result["payload_digest"] = digest(result, ("payload_digest",))
    return result


def norm_squared(values: list[float]) -> float:
    return sum(float(value) * float(value) for value in values)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


class JsonLineProcess:
    def __init__(self, command: list[str]) -> None:
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, bufsize=0,
        )

    def request(self, value: Mapping[str, Any]) -> dict[str, Any]:
        require(self.process.stdin is not None and self.process.stdout is not None, "process pipes unavailable")
        encoded = canonical(value) + b"\n"
        self.process.stdin.write(encoded)
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            error = self.process.stderr.read().decode("utf-8", "replace") if self.process.stderr else ""
            raise RuntimeError(f"process exited without response: {error[:2048]}")
        payload = json.loads(line)
        require(isinstance(payload, dict), "process response must be an object")
        return payload

    def finish(self, request: Mapping[str, Any]) -> None:
        if self.process.poll() is None:
            response = self.request(request)
            require(response.get("status") == "closed", "process refused shutdown")
        if self.process.stdin:
            self.process.stdin.close()
        self.process.wait(timeout=3)
        require(self.process.returncode == 0, "process shutdown failed")


def rollout_command(runner: Path, sequence: int, duration: float, state: Mapping[str, Any], effort: float) -> list[str]:
    values = [
        sequence, duration,
        *state["base_position_world_m"],
        *state["base_linear_velocity_world_m_s"],
        *state["base_angular_velocity_world_rad_s"],
        state["joint_position_m"], state["joint_velocity_m_s"], effort,
    ]
    return [str(runner), "--rollout", *(format(float(value), ".17g") if index else str(int(value)) for index, value in enumerate(values))]


def plan_command(
    runner: Path, protocol: Mapping[str, Any], sequence: int, state: Mapping[str, Any], remaining: int,
) -> list[str]:
    amendment = protocol["amendment"]
    values = [
        sequence, protocol["episode"]["step_duration_s"],
        *state["base_position_world_m"], *state["base_linear_velocity_world_m_s"],
        *state["base_angular_velocity_world_rad_s"], state["joint_position_m"],
        state["joint_velocity_m_s"], protocol["episode"]["goal"]["joint_position_m"],
        min(int(amendment["planning_horizon_cycles"]), remaining), int(amendment["beam_width"]),
    ]
    return [str(runner), "--plan", *(format(float(value), ".17g") if index else str(int(value)) for index, value in enumerate(values))]


def evaluate_candidates(
    runner: Path, protocol: Mapping[str, Any], sequence: int,
    state: Mapping[str, Any], remaining: int, candidate_order: list[float] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    episode = protocol["episode"]
    candidates = list(candidate_order if candidate_order is not None else episode["candidate_efforts_n"])
    cost_spec = episode["cost"]
    goal = episode["goal"]["joint_position_m"]
    evaluated: list[dict[str, Any]] = []
    for effort in candidates:
        completed = subprocess.run(
            rollout_command(runner, sequence, float(episode["step_duration_s"]), state, float(effort)),
            capture_output=True, timeout=2.0, check=False,
        )
        require(completed.returncode == 0 and not completed.stderr, f"ABI v269 rollout failed for effort {effort}")
        require(len(completed.stdout) <= 32768, "ABI v269 rollout output oversized")
        predicted = json.loads(completed.stdout)
        require(predicted.get("schema") == "worldmodel.abi269-arbitrary-state-rollout.v1", "rollout schema mismatch")
        require(predicted.get("protocol_identity") == protocol["protocol_identity"], "rollout protocol mismatch")
        require(predicted.get("sequence") == sequence, "rollout sequence mismatch")
        require(predicted.get("execution_authorized") is False, "rollout claimed authority")
        cost = (
            float(cost_spec["joint_position_error_squared_weight"])
            * (float(predicted["joint_position_m"]) - float(goal)) ** 2
            + float(cost_spec["joint_velocity_squared_weight"])
            * float(predicted["joint_velocity_m_s"]) ** 2
            + float(cost_spec["base_linear_speed_squared_weight"])
            * norm_squared(predicted["base_linear_velocity_world_m_s"])
            + float(cost_spec["effort_squared_weight"]) * float(effort) ** 2
        )
        evaluated.append({
            "effort_n": float(effort), "cost": cost,
            "prediction": predicted,
            "prediction_identity": hashlib.sha256(canonical(predicted)).hexdigest(),
        })
    completed = subprocess.run(
        plan_command(runner, protocol, sequence, state, remaining),
        capture_output=True, timeout=5.0, check=False,
    )
    require(completed.returncode == 0 and not completed.stderr, "ABI v269 finite-horizon plan failed")
    require(len(completed.stdout) <= 32768, "ABI v269 plan output oversized")
    plan = json.loads(completed.stdout)
    require(plan.get("schema") == "worldmodel.abi269-beam-plan.v1", "plan schema mismatch")
    require(plan.get("protocol_identity") == protocol["amendment"]["identity"], "plan amendment mismatch")
    require(plan.get("sequence") == sequence and plan.get("execution_authorized") is False, "plan lineage or authority mismatch")
    selected_effort = float(plan["selected_effort_n"])
    matches = [item for item in evaluated if item["effort_n"] == selected_effort]
    require(len(matches) == 1, "plan selected an effort outside the frozen candidate set")
    return matches[0], evaluated, plan


def gateway_identity(config: Mapping[str, Any], session: str, kind: str, sequence: int, timestamp: float) -> dict[str, Any]:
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


def gateway_sensor(
    config: Mapping[str, Any], session: str, sequence: int, timestamp: float,
    state: Mapping[str, Any], prior_effort: float, contact_impulse: float,
    friction: float, cumulative_work: float, protocol: Mapping[str, Any],
) -> dict[str, Any]:
    embodiment = protocol["embodiment"]
    base_kinetic = 0.5 * float(embodiment["base_mass_kg"]) * norm_squared(state["base_linear_velocity_world_m_s"])
    joint_kinetic = 0.5 * float(embodiment["link_mass_kg"]) * float(state["joint_velocity_m_s"]) ** 2
    return seal({
        **gateway_identity(config, session, "sensor", sequence, timestamp),
        "joint_position": [float(state["joint_position_m"]), 0.0],
        "joint_velocity": [float(state["joint_velocity_m_s"]), 0.0],
        "joint_effort": [float(prior_effort), 0.0],
        "base_linear_velocity_m_s": list(state["base_linear_velocity_world_m_s"]),
        "base_angular_velocity_rad_s": list(state["base_angular_velocity_world_rad_s"]),
        "end_effector_position_world_m": list(state["terminal_position_world_m"]),
        "maximum_contact_impulse_n_s": float(contact_impulse),
        "friction_coefficient": float(friction),
        "kinetic_energy_j": base_kinetic + joint_kinetic,
        "cumulative_work_j": float(cumulative_work),
        "uncertainty_radius": 0.01,
        "protective_stop": False,
        "emergency_stop": False,
        "sensors_valid": True,
    })


def gateway_proposal(
    config: Mapping[str, Any], session: str, sequence: int, timestamp: float,
    selected: Mapping[str, Any], current_state: Mapping[str, Any],
) -> dict[str, Any]:
    predicted = selected["prediction"]
    work = float(selected["effort_n"]) * (
        float(predicted["joint_position_m"]) - float(current_state["joint_position_m"])
    )
    return seal({
        **gateway_identity(config, session, "proposal", sequence, timestamp),
        "sensor_sequence": sequence,
        "command_id": f"round625-command-{sequence}",
        "command_family": "joint_effort",
        "joint_effort": [float(selected["effort_n"]), 0.0],
        "predicted_work_j": work,
        "uncertainty_radius": 0.01,
        "analysis_only": True,
        "execution_authorized": False,
    })


def run_episode(
    protocol: Mapping[str, Any], gateway_config: Mapping[str, Any], gateway_path: Path,
    runner: Path, plant_path: Path, protocol_path: Path, *, contact: bool,
    candidate_order: list[float] | None = None, session_suffix: str = "base",
) -> dict[str, Any]:
    episode = protocol["episode"]
    session = f"round625-{session_suffix}"
    gateway = JsonLineProcess([sys.executable, str(gateway_path), "--config", str(gateway_config["_path"])])
    plant = JsonLineProcess([sys.executable, str(plant_path), "--protocol", str(protocol_path)])
    gateway_ready = gateway.request({"op": "initialize", "mode": "virtual_active", "session_id": session})
    plant_ready = plant.request({
        "op": "initialize", "protocol_identity": protocol["protocol_identity"],
        "session_id": session, "contact": contact,
    })
    require(gateway_ready.get("status") == "ready" and gateway_ready.get("physical_execution_authorized") is False, "gateway initialization failed")
    require(plant_ready.get("status") == "ready" and plant_ready.get("physical_execution_authorized") is False, "plant initialization failed")
    state = plant_ready["state"]
    initial_identity = state["state_identity"]
    initial_error = abs(float(state["joint_position_m"]) - float(episode["goal"]["joint_position_m"]))
    prior_effort = 0.0
    prior_contact_impulse = 0.0
    cumulative_work = 0.0
    traces: list[dict[str, Any]] = []
    try:
        for sequence in range(int(episode["maximum_cycles"])):
            timestamp = 1000.0 + sequence * float(episode["step_duration_s"])
            selected, candidates, plan = evaluate_candidates(
                runner, protocol, sequence, state,
                int(episode["maximum_cycles"]) - sequence, candidate_order,
            )
            sensor = gateway_sensor(
                gateway_config, session, sequence, timestamp, state, prior_effort,
                prior_contact_impulse,
                float(protocol["contact_variant"]["friction_coefficient"] if contact else 0.0),
                cumulative_work, protocol,
            )
            proposal = gateway_proposal(gateway_config, session, sequence, timestamp, selected, state)
            cycle = gateway.request({"op": "cycle", "now_s": timestamp, "sensor": sensor, "proposal": proposal})
            require(cycle.get("status") == "ok", "gateway cycle failed")
            decision = cycle["decision"]
            require(decision["permitted"] and decision["virtual_dispatch_authorized"], f"gateway refused cycle {sequence}: {decision['hazards']}")
            require(decision["physical_execution_authorized"] is False, "gateway claimed physical authority")
            require(decision["joint_effort"] == [selected["effort_n"], 0.0], "gateway changed selected effort")
            plant_result = plant.request({
                "op": "step", "protocol_identity": protocol["protocol_identity"],
                "session_id": session, "sequence": sequence,
                "decision_id": decision["decision_id"],
                "effort_n": selected["effort_n"],
                "duration_s": episode["step_duration_s"],
                "prior_state_identity": state["state_identity"],
                "virtual_dispatch_authorized": True,
                "physical_execution_authorized": False,
            })
            require(plant_result.get("status") == "ok", f"plant step failed: {plant_result}")
            plant_outcome = plant_result["outcome"]
            require(plant_outcome["accepted"] and plant_outcome["physical_execution_authorized"] is False, "plant outcome authority failure")
            ack = seal({
                **gateway_identity(gateway_config, session, "acknowledgement", sequence, timestamp + 0.001),
                "decision_id": decision["decision_id"],
                "decision_sequence": decision["sequence"],
                "accepted": True,
                "command_digest": cycle["command_digest"],
            })
            ack_result = gateway.request({"op": "acknowledge", "now_s": timestamp + 0.001, "frame": ack})
            require(ack_result.get("status") == "accepted", f"gateway acknowledgement failed: {ack_result}")
            measured = plant_outcome["measured_state"]
            displacement = float(measured["joint_position_m"]) - float(state["joint_position_m"])
            cumulative_work += float(selected["effort_n"]) * displacement
            base_kinetic = 0.5 * float(protocol["embodiment"]["base_mass_kg"]) * norm_squared(measured["base_linear_velocity_world_m_s"])
            joint_kinetic = 0.5 * float(protocol["embodiment"]["link_mass_kg"]) * float(measured["joint_velocity_m_s"]) ** 2
            outcome = seal({
                **gateway_identity(gateway_config, session, "outcome", sequence, timestamp + 0.002),
                "decision_id": decision["decision_id"], "ack_sequence": sequence,
                "joint_position": [float(measured["joint_position_m"]), 0.0],
                "joint_velocity": [float(measured["joint_velocity_m_s"]), 0.0],
                "joint_effort": [float(selected["effort_n"]), 0.0],
                "base_linear_velocity_m_s": list(measured["base_linear_velocity_world_m_s"]),
                "base_angular_velocity_rad_s": list(measured["base_angular_velocity_world_rad_s"]),
                "end_effector_position_world_m": list(measured["terminal_position_world_m"]),
                "maximum_contact_impulse_n_s": float(plant_outcome["accumulated_normal_impulse_n_s"]),
                "friction_coefficient": float(protocol["contact_variant"]["friction_coefficient"] if contact else 0.0),
                "kinetic_energy_j": base_kinetic + joint_kinetic,
                "cumulative_work_j": cumulative_work,
                "uncertainty_radius": 0.01,
            })
            outcome_result = gateway.request({"op": "outcome", "now_s": timestamp + 0.002, "frame": outcome})
            require(outcome_result.get("status") == "accepted", f"gateway outcome failed: {outcome_result}")
            predicted = selected["prediction"]
            residual = {
                "base_linear_velocity_abs": [abs(float(predicted["base_linear_velocity_world_m_s"][i]) - float(measured["base_linear_velocity_world_m_s"][i])) for i in range(3)],
                "joint_position_abs_m": abs(float(predicted["joint_position_m"]) - float(measured["joint_position_m"])),
                "joint_velocity_abs_m_s": abs(float(predicted["joint_velocity_m_s"]) - float(measured["joint_velocity_m_s"])),
            }
            traces.append({
                "sequence": sequence,
                "prior_state_identity": state["state_identity"],
                "sensor_digest": sensor["payload_digest"],
                "candidate_prediction_identities": [item["prediction_identity"] for item in candidates],
                "candidate_costs": [{"effort_n": item["effort_n"], "cost": item["cost"]} for item in candidates],
                "selected_effort_n": selected["effort_n"],
                "planning_horizon": plan["horizon"],
                "planning_expanded_nodes": plan["expanded_nodes"],
                "planning_terminal_cost": plan["terminal_cost"],
                "planning_action_sequence_n": plan["action_sequence_n"],
                "planning_transition_identities": plan["transition_identities"],
                "decision_id": decision["decision_id"],
                "decision_audit_hash": decision["audit_hash"],
                "plant_outcome_identity": plant_outcome["outcome_identity"],
                "measured_state_identity": measured["state_identity"],
                "contact_count": plant_outcome["maximum_contact_count"],
                "contact_impulse_n_s": plant_outcome["accumulated_normal_impulse_n_s"],
                "prediction_residual": residual,
                "goal_error_m": abs(float(measured["joint_position_m"]) - float(episode["goal"]["joint_position_m"])),
                "outcome_audit_hash": outcome_result["audit_hash"],
            })
            state = measured
            prior_effort = float(selected["effort_n"])
            prior_contact_impulse = float(plant_outcome["accumulated_normal_impulse_n_s"])
    finally:
        gateway.finish({"op": "shutdown"})
        plant.finish({"op": "shutdown"})
    final_error = abs(float(state["joint_position_m"]) - float(episode["goal"]["joint_position_m"]))
    final_velocity = abs(float(state["joint_velocity_m_s"]))
    return {
        "session_id": session, "contact": contact,
        "initial_state_identity": initial_identity,
        "final_state_identity": state["state_identity"],
        "cycles": len(traces), "initial_goal_error_m": initial_error,
        "final_goal_error_m": final_error, "final_joint_velocity_m_s": final_velocity,
        "terminal_position_tolerance_m": episode["goal"]["terminal_position_tolerance_m"],
        "terminal_velocity_tolerance_m_s": episode["goal"]["terminal_velocity_tolerance_m_s"],
        "terminal_reached": final_error <= float(episode["goal"]["terminal_position_tolerance_m"])
            and final_velocity <= float(episode["goal"]["terminal_velocity_tolerance_m_s"]),
        "cumulative_work_j": cumulative_work,
        "maximum_contact_impulse_n_s": max((item["contact_impulse_n_s"] for item in traces), default=0.0),
        "maximum_prediction_residual": {
            "base_linear_velocity_abs": [max(item["prediction_residual"]["base_linear_velocity_abs"][i] for item in traces) for i in range(3)],
            "joint_position_abs_m": max(item["prediction_residual"]["joint_position_abs_m"] for item in traces),
            "joint_velocity_abs_m_s": max(item["prediction_residual"]["joint_velocity_abs_m_s"] for item in traces),
        },
        "traces": traces,
        "physical_execution_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--gateway-config", required=True, type=Path)
    parser.add_argument("--gateway", required=True, type=Path)
    parser.add_argument("--runner", required=True, type=Path)
    parser.add_argument("--plant", required=True, type=Path)
    parser.add_argument("--contact", action="store_true")
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()
    try:
        protocol = json.loads(arguments.protocol.read_text(encoding="utf-8"))
        gateway_config = json.loads(arguments.gateway_config.read_text(encoding="utf-8"))
        gateway_config["_path"] = str(arguments.gateway_config.resolve())
        result = run_episode(
            protocol, gateway_config, arguments.gateway.resolve(), arguments.runner.resolve(),
            arguments.plant.resolve(), arguments.protocol.resolve(), contact=arguments.contact,
        )
        evidence = {
            "schema": "worldmodel.round625-closed-loop-episode.v1",
            "protocol_identity": protocol["protocol_identity"],
            "status": "pass" if result["terminal_reached"] else "unresolved",
            "episode": result,
            "physical_execution_authorized": False,
        }
        if arguments.output:
            arguments.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(evidence, sort_keys=True))
        return 0 if result["terminal_reached"] else 3
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "unresolved", "error": str(error), "physical_execution_authorized": False}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
