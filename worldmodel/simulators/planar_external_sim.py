"""Process-isolated JSON-lines planar reference simulator.

This intentionally uses only the Python standard library and does not import
the worldmodel implementation.  It is an adapter/protocol integration target,
not a third-party physics engine or hardware simulator.
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any


state: dict[str, Any] | None = None


def respond(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    try:
        request = json.loads(line)
        operation = request.get("op")
        if operation == "init":
            state = {
                "task_family": request["task_family"],
                "robot_position_m": [float(value) for value in request["robot_position_m"]],
                "object_position_m": (
                    [float(value) for value in request["object_position_m"]]
                    if request.get("object_position_m") is not None
                    else None
                ),
                "actuator_gain": float(request["actuator_gain"]),
                "contact_efficiency": (
                    float(request["contact_efficiency"])
                    if request.get("contact_efficiency") is not None
                    else 1.0
                ),
                "workspace_bounds_m": request["workspace_bounds_m"],
                "max_speed_m_s": float(request["max_speed_m_s"]),
                "time_s": 0.0,
                "step_index": 0,
            }
            respond({"ok": True, "protocol": "worldmodel-planar-jsonl/1.0"})
        elif operation == "step":
            if state is None:
                raise ValueError("simulator is not initialized")
            velocity = tuple(float(value) for value in request["velocity_m_s"])
            duration = float(request["duration_s"])
            speed = math.hypot(*velocity)
            if not math.isfinite(speed) or duration <= 0 or speed > state["max_speed_m_s"] + 1e-9:
                respond({"ok": True, "status": "unsafe", "reason": "invalid speed or duration"})
                continue
            displacement = (
                velocity[0] * duration * state["actuator_gain"],
                velocity[1] * duration * state["actuator_gain"],
            )
            robot = state["robot_position_m"]
            new_robot = [robot[0] + displacement[0], robot[1] + displacement[1]]
            new_object = state["object_position_m"]
            if state["task_family"] == "push" and new_object is not None:
                contact = math.dist(robot, new_object) <= 0.08
                if contact:
                    new_object = [
                        new_object[0] + displacement[0] * state["contact_efficiency"],
                        new_object[1] + displacement[1] * state["contact_efficiency"],
                    ]
            minimum, maximum = state["workspace_bounds_m"]
            values = [*new_robot, *(new_object or [])]
            unsafe = any(
                value < minimum[index % 2] or value > maximum[index % 2]
                for index, value in enumerate(values)
            )
            if unsafe:
                respond({"ok": True, "status": "unsafe", "reason": "workspace violation"})
                continue
            state["robot_position_m"] = new_robot
            state["object_position_m"] = new_object
            state["time_s"] += duration
            state["step_index"] += 1
            response_state = {"robot_position_m": new_robot}
            if new_object is not None:
                response_state["object_position_m"] = new_object
            respond(
                {
                    "ok": True,
                    "status": "ok",
                    "step_index": state["step_index"],
                    "time_s": state["time_s"],
                    "state": response_state,
                }
            )
        elif operation == "shutdown":
            respond({"ok": True, "status": "shutdown"})
            break
        else:
            raise ValueError(f"unknown operation {operation!r}")
    except Exception as error:  # protocol boundary must return structured errors
        respond({"ok": False, "error": f"{type(error).__name__}: {error}"})
