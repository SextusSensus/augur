"""Standalone JSON-lines bridge to the third-party PyBullet physics engine."""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import pybullet as physics

PROTOCOL = "worldmodel-planar-jsonl/1.0"
client: int | None = None
state: dict[str, Any] | None = None


def finite_parameter(request: dict[str, Any], name: str, default: float, *, minimum: float, maximum: float) -> float:
    value = float(request.get(name, default))
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be finite and within [{minimum}, {maximum}]")
    return value


def latency_parameter(request: dict[str, Any]) -> int:
    value = request.get("command_latency_substeps", 0)
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 120:
        raise ValueError("command_latency_substeps must be an integer within [0, 120]")
    return value


def respond(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n"); sys.stdout.flush()


def position(body: int) -> list[float]:
    value, _ = physics.getBasePositionAndOrientation(body, physicsClientId=client)
    return [float(value[0]), float(value[1])]


def shutdown() -> None:
    global client, state
    if client is not None: physics.disconnect(physicsClientId=client)
    client = None; state = None


for line in sys.stdin:
    try:
        request = json.loads(line); operation = request.get("op")
        if operation == "init":
            shutdown(); client = physics.connect(physics.DIRECT)
            physics.resetSimulation(physicsClientId=client); physics.setGravity(0, 0, 0, physicsClientId=client)
            physics.setPhysicsEngineParameter(fixedTimeStep=1/240, numSolverIterations=100, deterministicOverlappingPairs=1, physicsClientId=client)
            robot_radius = finite_parameter(request, "robot_radius_m", 0.04, minimum=0.005, maximum=0.20)
            object_radius = finite_parameter(request, "object_radius_m", 0.04, minimum=0.005, maximum=0.20)
            object_mass = finite_parameter(request, "object_mass_kg", 0.22, minimum=0.001, maximum=20.0)
            lateral_friction = finite_parameter(request, "lateral_friction", 0.55, minimum=0.0, maximum=5.0)
            linear_damping = finite_parameter(request, "linear_damping", 0.72, minimum=0.0, maximum=1.0)
            latency_substeps = latency_parameter(request)
            robot_collision = physics.createCollisionShape(physics.GEOM_SPHERE, radius=robot_radius, physicsClientId=client)
            robot_xy = request["robot_position_m"]
            robot = physics.createMultiBody(baseMass=0, baseCollisionShapeIndex=robot_collision, basePosition=[robot_xy[0], robot_xy[1], 0], physicsClientId=client)
            object_body = None
            if request.get("object_position_m") is not None:
                object_xy = request["object_position_m"]
                object_collision = physics.createCollisionShape(physics.GEOM_SPHERE, radius=object_radius, physicsClientId=client)
                object_body = physics.createMultiBody(baseMass=object_mass, baseCollisionShapeIndex=object_collision, basePosition=[object_xy[0], object_xy[1], 0], physicsClientId=client)
                physics.changeDynamics(object_body, -1, lateralFriction=lateral_friction, restitution=0.0, linearDamping=linear_damping, angularDamping=1.0, physicsClientId=client)
            state = {"task_family":request["task_family"], "robot":robot, "object":object_body, "actuator_gain":finite_parameter(request, "actuator_gain", 1.0, minimum=0.05, maximum=3.0), "workspace":request["workspace_bounds_m"], "max_speed":float(request["max_speed_m_s"]), "time_s":0.0, "step_index":0, "command_latency_substeps":latency_substeps}
            respond({"ok":True,"protocol":PROTOCOL,"engine":"PyBullet","api_version":physics.getAPIVersion()})
        elif operation == "step":
            if state is None or client is None: raise ValueError("simulator is not initialized")
            velocity = [float(x) for x in request["velocity_m_s"]]; duration = float(request["duration_s"]); speed=math.hypot(*velocity)
            if not math.isfinite(speed) or duration <= 0 or speed > state["max_speed"]+1e-9:
                respond({"ok":True,"status":"unsafe","reason":"invalid speed or duration"}); continue
            start = position(state["robot"]); steps=max(1,round(duration*240)); gain=state["actuator_gain"]
            for index in range(steps):
                active_substeps=max(0,index+1-state["command_latency_substeps"])
                fraction=active_substeps/steps; xy=[start[0]+velocity[0]*duration*gain*fraction,start[1]+velocity[1]*duration*gain*fraction]
                physics.resetBasePositionAndOrientation(state["robot"],[xy[0],xy[1],0],[0,0,0,1],physicsClientId=client)
                physics.stepSimulation(physicsClientId=client)
                # Quasi-static planar manipulation: PyBullet resolves contact,
                # while momentum is damped between 240 Hz controller substeps.
                # This avoids an unphysical free-floating object accumulating
                # impulse from a massless kinematic end effector.
                if state["object"] is not None:
                    physics.resetBaseVelocity(state["object"], [0, 0, 0], [0, 0, 0], physicsClientId=client)
            robot_xy=position(state["robot"]); object_xy=position(state["object"]) if state["object"] is not None else None
            minimum,maximum=state["workspace"]; values=[*robot_xy,*(object_xy or [])]
            if any(value<minimum[i%2] or value>maximum[i%2] for i,value in enumerate(values)):
                respond({"ok":True,"status":"unsafe","reason":"workspace violation"}); continue
            state["time_s"]+=duration; state["step_index"]+=1; result={"robot_position_m":robot_xy}
            if object_xy is not None: result["object_position_m"]=object_xy
            respond({"ok":True,"status":"ok","step_index":state["step_index"],"time_s":state["time_s"],"state":result,"engine":"PyBullet"})
        elif operation == "shutdown":
            shutdown(); respond({"ok":True,"status":"shutdown"}); break
        else: raise ValueError(f"unknown operation {operation!r}")
    except Exception as error:
        respond({"ok":False,"error":f"{type(error).__name__}: {error}"})
