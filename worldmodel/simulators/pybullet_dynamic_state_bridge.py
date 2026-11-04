"""Velocity-initialization adapter for the immutable mechanism bridge.

The underlying Round 27+ bridge remains byte-for-byte unchanged. This process
adds one required ``object_velocity_m_s`` init field and applies it when the
dynamic object body is created, before any physics substep is executed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import runpy
import sys

import pybullet


class DynamicInitInput:
    def __init__(self, stream):
        self.stream = stream
        self.velocity = [0.0, 0.0]

    def __iter__(self):
        return self

    def __next__(self):
        line = next(self.stream)
        request = json.loads(line)
        if isinstance(request, dict) and request.get("op") == "init":
            value = request.pop("object_velocity_m_s", None)
            if (
                not isinstance(value, list)
                or len(value) != 2
                or any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value)
            ):
                raise ValueError("object_velocity_m_s must be a finite length-2 numeric list")
            self.velocity = [float(value[0]), float(value[1])]
            if not all(math.isfinite(item) and abs(item) <= 5.0 for item in self.velocity):
                raise ValueError("object_velocity_m_s must be finite within [-5, 5]")
        return json.dumps(request, separators=(",", ":")) + "\n"


dynamic_input = DynamicInitInput(sys.stdin)
original_output = sys.stdout


class DynamicInitOutput:
    def write(self, value):
        try:
            payload = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return original_output.write(value)
        if (
            isinstance(payload, dict)
            and payload.get("ok") is True
            and "api_version" in payload
            and "fixed_dt_s" in payload
        ):
            payload["initialized_object_velocity_m_s"] = list(dynamic_input.velocity)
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
        client = kwargs.get("physicsClientId", 0)
        pybullet.resetBaseVelocity(
            body,
            linearVelocity=[dynamic_input.velocity[0], dynamic_input.velocity[1], 0.0],
            angularVelocity=[0.0, 0.0, 0.0],
            physicsClientId=client,
        )
    return body


sys.stdin = dynamic_input
sys.stdout = DynamicInitOutput()
pybullet.createMultiBody = create_with_velocity
runpy.run_path(
    str(Path(__file__).with_name("pybullet_mechanism_bridge.py")),
    run_name="__main__",
)
