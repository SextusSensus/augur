"""Process-isolated PyBullet substrate for structured mechanism experiments."""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import pybullet as physics

PROTOCOL = "worldmodel-mechanism-jsonl/1.0"
FIXED_DT = 1.0 / 240.0
GRAVITY_M_S2 = -9.81
client: int | None = None
state: dict[str, Any] | None = None


def respond(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def finite(payload: dict[str, Any], name: str, low: float, high: float) -> float:
    if name not in payload or isinstance(payload[name], bool):
        raise ValueError(f"{name} is required and must be numeric")
    value = float(payload[name])
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite within [{low}, {high}]")
    return value


def integer(payload: dict[str, Any], name: str, low: int, high: int) -> int:
    value = payload.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer within [{low}, {high}]")
    return value


def vector2(payload: dict[str, Any], name: str) -> list[float]:
    value = payload.get(name)
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must be a length-2 list")
    result = [float(item) for item in value]
    if not all(math.isfinite(item) for item in result):
        raise ValueError(f"{name} must be finite")
    return result


def shutdown() -> None:
    global client, state
    if client is not None:
        physics.disconnect(physicsClientId=client)
    client = None
    state = None


def body_state(body: int) -> tuple[list[float], list[float], list[float]]:
    position, _ = physics.getBasePositionAndOrientation(body, physicsClientId=client)
    linear, angular = physics.getBaseVelocity(body, physicsClientId=client)
    return [float(position[0]), float(position[1])], [float(value) for value in linear], [float(value) for value in angular]


def kinetic_energy(linear: list[float], angular: list[float]) -> float:
    assert state is not None
    translational = 0.5 * state["mass"] * sum(value * value for value in linear)
    inertia = state["inertia"]
    rotational = 0.5 * sum(inertia[index] * angular[index] ** 2 for index in range(3))
    return float(translational + rotational)


for line in sys.stdin:
    try:
        request = json.loads(line)
        if not isinstance(request, dict):
            raise ValueError("request must be a JSON object")
        operation = request.get("op")
        if operation == "init":
            required = {
                "op", "robot_position_m", "object_position_m", "object_mass_kg",
                "object_side_m", "pusher_radius_m", "lateral_friction",
                "restitution", "linear_damping", "angular_damping",
                "contact_stiffness_n_m", "contact_damping_n_s_m",
                "command_latency_substeps", "actuator_gain", "max_speed_m_s",
                "workspace_half_extent_m",
            }
            if set(request) != required:
                raise ValueError(f"init fields must be exactly {sorted(required)}")
            robot_xy = vector2(request, "robot_position_m")
            object_xy = vector2(request, "object_position_m")
            mass = finite(request, "object_mass_kg", 0.001, 20.0)
            side = finite(request, "object_side_m", 0.01, 0.40)
            pusher_radius = finite(request, "pusher_radius_m", 0.005, 0.20)
            friction = finite(request, "lateral_friction", 0.0, 5.0)
            restitution = finite(request, "restitution", 0.0, 1.0)
            linear_damping = finite(request, "linear_damping", 0.0, 1.0)
            angular_damping = finite(request, "angular_damping", 0.0, 1.0)
            stiffness = finite(request, "contact_stiffness_n_m", 1.0, 1e7)
            contact_damping = finite(request, "contact_damping_n_s_m", 0.0, 1e6)
            latency = integer(request, "command_latency_substeps", 0, 240)
            gain = finite(request, "actuator_gain", 0.05, 3.0)
            max_speed = finite(request, "max_speed_m_s", 0.01, 5.0)
            workspace = finite(request, "workspace_half_extent_m", 0.2, 10.0)
            shutdown()
            client = physics.connect(physics.DIRECT)
            physics.resetSimulation(physicsClientId=client)
            physics.setGravity(0.0, 0.0, GRAVITY_M_S2, physicsClientId=client)
            physics.setPhysicsEngineParameter(
                fixedTimeStep=FIXED_DT, numSolverIterations=150,
                deterministicOverlappingPairs=1, enableConeFriction=1,
                physicsClientId=client,
            )
            plane_shape = physics.createCollisionShape(physics.GEOM_PLANE, physicsClientId=client)
            plane = physics.createMultiBody(baseMass=0.0, baseCollisionShapeIndex=plane_shape, physicsClientId=client)
            physics.changeDynamics(plane, -1, lateralFriction=1.0, restitution=0.0, physicsClientId=client)
            object_shape = physics.createCollisionShape(
                physics.GEOM_BOX, halfExtents=[side / 2, side / 2, side / 2], physicsClientId=client
            )
            object_body = physics.createMultiBody(
                baseMass=mass, baseCollisionShapeIndex=object_shape,
                basePosition=[object_xy[0], object_xy[1], side / 2], physicsClientId=client,
            )
            physics.changeDynamics(
                object_body, -1, lateralFriction=friction, restitution=restitution,
                linearDamping=linear_damping, angularDamping=angular_damping,
                contactStiffness=stiffness, contactDamping=contact_damping,
                physicsClientId=client,
            )
            pusher_shape = physics.createCollisionShape(
                physics.GEOM_SPHERE, radius=pusher_radius, physicsClientId=client
            )
            pusher = physics.createMultiBody(
                baseMass=0.0, baseCollisionShapeIndex=pusher_shape,
                basePosition=[robot_xy[0], robot_xy[1], side / 2], physicsClientId=client,
            )
            inertia = physics.getDynamicsInfo(object_body, -1, physicsClientId=client)[2]
            state = {
                "plane": plane, "object": object_body, "robot": pusher,
                "mass": mass, "inertia": [float(value) for value in inertia],
                "side": side, "radius": pusher_radius, "latency": latency,
                "gain": gain, "max_speed": max_speed, "workspace": workspace,
                "physics_steps": 0, "time_s": 0.0,
            }
            respond({
                "ok": True, "protocol": PROTOCOL, "engine": "PyBullet",
                "api_version": physics.getAPIVersion(), "fixed_dt_s": FIXED_DT,
                "gravity_m_s2": GRAVITY_M_S2, "support_plane": True,
                "persistent_object_velocity": True,
            })
        elif operation == "step":
            if state is None or client is None:
                raise ValueError("simulator is not initialized")
            if set(request) != {"op", "velocity_m_s", "duration_s"}:
                raise ValueError("step fields must be exactly op, velocity_m_s, duration_s")
            velocity = vector2(request, "velocity_m_s")
            duration = finite(request, "duration_s", FIXED_DT, 2.0)
            speed = math.hypot(*velocity)
            if speed > state["max_speed"] + 1e-12:
                raise ValueError("commanded speed exceeds max_speed_m_s")
            steps = int(round(duration / FIXED_DT))
            if steps <= 0 or abs(steps * FIXED_DT - duration) > 1e-9:
                raise ValueError("duration_s must be an integer multiple of fixed_dt_s")
            robot_start, _, _ = body_state(state["robot"])
            peak_force = 0.0
            normal_impulse = 0.0
            maximum_penetration = 0.0
            first_contact_substep: int | None = None
            contact_substeps = 0
            maximum_energy = 0.0
            for substep in range(steps):
                active = max(0, substep + 1 - state["latency"])
                fraction = active / steps
                robot_xy = [
                    robot_start[0] + velocity[0] * duration * state["gain"] * fraction,
                    robot_start[1] + velocity[1] * duration * state["gain"] * fraction,
                ]
                physics.resetBasePositionAndOrientation(
                    state["robot"], [robot_xy[0], robot_xy[1], state["side"] / 2],
                    [0, 0, 0, 1], physicsClientId=client,
                )
                physics.stepSimulation(physicsClientId=client)
                contacts = physics.getContactPoints(
                    bodyA=state["robot"], bodyB=state["object"], physicsClientId=client
                )
                if contacts:
                    contact_substeps += 1
                    if first_contact_substep is None:
                        first_contact_substep = substep
                    forces = [max(0.0, float(point[9])) for point in contacts]
                    peak_force = max(peak_force, *forces)
                    normal_impulse += sum(forces) * FIXED_DT
                    maximum_penetration = max(
                        maximum_penetration,
                        max(max(0.0, -float(point[8])) for point in contacts),
                    )
                _, linear, angular = body_state(state["object"])
                maximum_energy = max(maximum_energy, kinetic_energy(linear, angular))
            robot_end, _, _ = body_state(state["robot"])
            object_xy, object_linear, object_angular = body_state(state["object"])
            if any(abs(value) > state["workspace"] for value in (*robot_end, *object_xy)):
                raise ValueError("workspace escape")
            energy = kinetic_energy(object_linear, object_angular)
            state["physics_steps"] += steps
            state["time_s"] += steps * FIXED_DT
            respond({
                "ok": True, "status": "ok", "protocol": PROTOCOL,
                "engine": "PyBullet", "time_s": state["time_s"],
                "physics_steps": state["physics_steps"], "fixed_steps": steps,
                "state": {
                    "robot_position_m": robot_end,
                    "object_position_m": object_xy,
                    "object_linear_velocity_m_s": object_linear,
                    "object_angular_velocity_rad_s": object_angular,
                },
                "contact": {
                    "occurred": contact_substeps > 0,
                    "contact_substeps": contact_substeps,
                    "first_contact_substep": first_contact_substep,
                    "peak_normal_force_n": peak_force,
                    "normal_impulse_n_s": normal_impulse,
                    "maximum_penetration_m": maximum_penetration,
                },
                "command": {
                    "velocity_m_s": velocity, "duration_s": duration,
                    "commanded_displacement_m": [velocity[0] * duration, velocity[1] * duration],
                    "realized_displacement_m": [robot_end[0] - robot_start[0], robot_end[1] - robot_start[1]],
                },
                "kinetic_energy_j": energy,
                "maximum_kinetic_energy_j": maximum_energy,
            })
        elif operation == "shutdown":
            if set(request) != {"op"}:
                raise ValueError("shutdown accepts only op")
            shutdown()
            respond({"ok": True, "status": "shutdown", "protocol": PROTOCOL})
            break
        else:
            raise ValueError(f"unknown operation {operation!r}")
    except Exception as error:
        respond({"ok": False, "error": f"{type(error).__name__}: {error}"})
