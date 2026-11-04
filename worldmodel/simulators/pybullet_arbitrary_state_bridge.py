"""Arbitrary-state initialization adapter with exact pre-substep acknowledgement."""
from __future__ import annotations

import json
import math
from pathlib import Path
import runpy
import sys

import pybullet


def vector(value, name, bound):
    if not isinstance(value, list) or len(value) != 2 or any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
        raise ValueError(f"{name} must be a finite length-2 numeric list")
    result = [float(value[0]), float(value[1])]
    if not all(math.isfinite(item) and abs(item) <= bound for item in result):
        raise ValueError(f"{name} must be finite within [-{bound}, {bound}]")
    return result


class ArbitraryStateInput:
    def __init__(self, stream):
        self.stream = stream
        self.velocity = [0.0, 0.0]
        self.object_position = [0.0, 0.0]
        self.robot_position = [0.0, 0.0]

    def __iter__(self):
        return self

    def __next__(self):
        request = json.loads(next(self.stream))
        if isinstance(request, dict) and request.get("op") == "init":
            self.velocity = vector(request.pop("object_velocity_m_s", None), "object_velocity_m_s", 5.0)
            self.object_position = vector(request.get("object_position_m"), "object_position_m", 10.0)
            self.robot_position = vector(request.get("robot_position_m"), "robot_position_m", 10.0)
        return json.dumps(request, separators=(",", ":")) + "\n"


adapter_input = ArbitraryStateInput(sys.stdin)
original_output = sys.stdout


class ArbitraryStateOutput:
    def write(self, value):
        try:
            payload = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return original_output.write(value)
        if isinstance(payload, dict) and payload.get("ok") is True and "api_version" in payload and "fixed_dt_s" in payload:
            payload["initialized_object_velocity_m_s"] = list(adapter_input.velocity)
            payload["initialized_object_position_m"] = list(adapter_input.object_position)
            payload["initialized_robot_position_m"] = list(adapter_input.robot_position)
            payload["prebranch_physics_substeps"] = 0
            value = json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n"
        return original_output.write(value)

    def flush(self):
        return original_output.flush()


original_create = pybullet.createMultiBody


def create_with_velocity(*args, **kwargs):
    body = original_create(*args, **kwargs)
    mass = kwargs.get("baseMass", args[0] if args else 0.0)
    if float(mass) > 0.0:
        pybullet.resetBaseVelocity(body, linearVelocity=[adapter_input.velocity[0], adapter_input.velocity[1], 0.0], angularVelocity=[0.0, 0.0, 0.0], physicsClientId=kwargs.get("physicsClientId", 0))
    return body


sys.stdin = adapter_input
sys.stdout = ArbitraryStateOutput()
pybullet.createMultiBody = create_with_velocity
runpy.run_path(str(Path(__file__).with_name("pybullet_mechanism_bridge.py")), run_name="__main__")
