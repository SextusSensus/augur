#!/usr/bin/env python3
"""Translate synchronized environment snapshots into bounded ABI-v269 decisions."""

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


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


class Bridge:
    def __init__(self, protocol: Mapping[str, Any], runner: Path, session_id: str) -> None:
        require(runner.is_file() and bool(session_id), "bridge initialization")
        self.protocol = protocol
        self.runner = runner
        self.session_id = session_id
        self.last_sequence = -1
        self.last_state_identity = ""

    def decide(self, state: Any) -> dict[str, Any]:
        require(isinstance(state, dict), "state schema")
        require(state.get("schema") == "worldmodel.synchronized-environment-state.v1", "state schema")
        require(state.get("protocol_identity") == self.protocol["protocol_identity"], "protocol identity")
        require(state.get("physical_execution_authorized") is False and state.get("fusion_execution_authorized") is False, "state authority")
        require(state.get("state_identity") == digest(state, ("state_identity",)), "state identity")
        sequence = state.get("sequence")
        require(isinstance(sequence, int) and not isinstance(sequence, bool) and sequence == self.last_sequence + 1, "state sequence")
        if self.last_state_identity:
            require(state["state_identity"] != self.last_state_identity, "state replay")
        required_vectors = ("base_position_world_m", "base_linear_velocity_world_m_s", "base_angular_velocity_world_rad_s")
        require(all(isinstance(state.get(key), list) and len(state[key]) == 3 and all(finite(item) for item in state[key]) for key in required_vectors), "state vectors")
        require(finite(state.get("joint_position_m")) and finite(state.get("joint_velocity_m_s")), "joint state")
        require(isinstance(state.get("objects"), list) and state["objects"], "object support")
        terminal = [
            float(state["base_position_world_m"][0]) + float(state["joint_position_m"]),
            float(state["base_position_world_m"][1]), float(state["base_position_world_m"][2]),
        ]
        clearances: list[float] = []
        for item in state["objects"]:
            require(isinstance(item, dict) and isinstance(item.get("object_id"), str), "object state")
            position = item.get("position_world_m")
            extent = item.get("extent_m")
            require(isinstance(position, list) and len(position) == 3 and isinstance(extent, list) and len(extent) == 3, "object geometry")
            delta = [max(abs(float(position[index]) - terminal[index]) - 0.5 * float(extent[index]), 0.0) for index in range(3)]
            clearances.append(math.sqrt(sum(value * value for value in delta)))
        minimum_clearance = min(clearances)
        bridge_spec = self.protocol["reasoning_bridge"]
        hazards: list[str] = []
        if minimum_clearance < float(bridge_spec["minimum_object_clearance_m"]):
            hazards.append("object_clearance")
        if state["contact"]["active"]:
            hazards.append("active_contact")
        plan: dict[str, Any] | None = None
        selected_effort = 0.0
        if not hazards:
            values: list[float | int] = [
                sequence, self.protocol["clock"]["output_period_s"],
                *state["base_position_world_m"], *state["base_linear_velocity_world_m_s"],
                *state["base_angular_velocity_world_rad_s"], state["joint_position_m"],
                state["joint_velocity_m_s"], bridge_spec["joint_goal_m"],
                bridge_spec["planning_horizon_cycles"], bridge_spec["beam_width"],
            ]
            command = [str(self.runner), "--plan"] + [
                str(int(value)) if index == 0 else format(float(value), ".17g")
                for index, value in enumerate(values)
            ]
            completed = subprocess.run(command, capture_output=True, timeout=5.0, check=False)
            require(completed.returncode == 0 and not completed.stderr and len(completed.stdout) <= 32768, "ABI planning process")
            plan = json.loads(completed.stdout)
            require(plan.get("schema") == "worldmodel.abi269-beam-plan.v1" and plan.get("execution_authorized") is False, "ABI plan schema")
            selected_effort = float(plan["selected_effort_n"])
        decision = {
            "schema": "worldmodel.environment-conditioned-reasoning-decision.v1",
            "protocol_identity": self.protocol["protocol_identity"], "session_id": self.session_id,
            "sequence": sequence, "state_identity": state["state_identity"],
            "minimum_object_clearance_m": minimum_clearance,
            "environment_resolved": not hazards, "hazards": hazards,
            "command_family": "joint_effort" if not hazards else "hold",
            "selected_effort_n": selected_effort,
            "abi_plan_identity": hashlib.sha256(canonical(plan)).hexdigest() if plan is not None else None,
            "analysis_only": True, "execution_authorized": False,
            "physical_execution_authorized": False,
        }
        sealed = {**decision, "decision_identity": digest(decision)}
        self.last_sequence = sequence
        self.last_state_identity = state["state_identity"]
        return {"status": "decision", "decision": sealed, "physical_execution_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--runner", required=True, type=Path)
    args = parser.parse_args()
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        require(protocol.get("schema") == "worldmodel.live-multisensor-environment-state-ingestion.v1", "protocol schema")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    bridge: Bridge | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > int(protocol["limits"]["maximum_frame_bytes"]):
                raise ValueError("oversized request")
            request = json.loads(raw)
            require(isinstance(request, dict), "request schema")
            if request.get("op") == "initialize":
                require(bridge is None and set(request) == {"op", "protocol_identity", "session_id"}, "initialize schema")
                require(request["protocol_identity"] == protocol["protocol_identity"], "initialize identity")
                bridge = Bridge(protocol, args.runner.resolve(), str(request["session_id"]))
                respond({"status": "ready", "physical_execution_authorized": False})
            elif request.get("op") == "decide":
                require(bridge is not None and set(request) == {"op", "state"}, "decide schema")
                respond(bridge.decide(request["state"]))
            elif request.get("op") == "shutdown":
                require(bridge is not None and set(request) == {"op"}, "shutdown schema")
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, json.JSONDecodeError) as error:
            respond({"status": "refused", "error": str(error), "state_advanced": False,
                     "physical_execution_authorized": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
