"""Independent PyBullet worker for the preregistered Round 623 protocol.

This process intentionally imports no WorldModel implementation module. It consumes
plain JSON scenario data and emits measured engine state plus engine provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
from typing import Any

import pybullet as bullet


def _finite_vector(value: Any, size: int, name: str) -> list[float]:
    if not isinstance(value, list) or len(value) != size:
        raise ValueError(f"{name} must contain {size} values")
    result = [float(item) for item in value]
    if not all(math.isfinite(item) for item in result):
        raise ValueError(f"{name} must be finite")
    return result


def _steps(duration: float, fixed_step: float) -> int:
    quotient = duration / fixed_step
    count = round(quotient)
    if count <= 0 or abs(count * fixed_step - duration) > 1.0e-12:
        raise ValueError("duration must be a positive integral number of fixed steps")
    return count


def _configure(client: int, settings: dict[str, Any], gravity: list[float]) -> float:
    fixed_step = float(settings["fixed_time_step_s"])
    if not math.isfinite(fixed_step) or fixed_step <= 0.0:
        raise ValueError("fixed_time_step_s must be finite and positive")
    bullet.setPhysicsEngineParameter(
        fixedTimeStep=fixed_step,
        numSolverIterations=int(settings["solver_iterations"]),
        deterministicOverlappingPairs=int(settings["deterministic_overlapping_pairs"]),
        numSubSteps=int(settings["num_sub_steps"]),
        physicsClientId=client,
    )
    bullet.setGravity(*gravity, physicsClientId=client)
    return fixed_step


def _base_fields(scenario: dict[str, Any]) -> tuple[dict[str, Any], list[float], list[float]]:
    base = scenario["base"]
    position = _finite_vector(base["position_world_m"], 3, "base position")
    orientation = _finite_vector(base["orientation_xyzw"], 4, "base orientation")
    if abs(sum(item * item for item in orientation) - 1.0) > 1.0e-12:
        raise ValueError("base orientation must be a unit quaternion")
    return base, position, orientation


def _run_free_base(client: int, scenario: dict[str, Any], fixed_step: float) -> dict[str, Any]:
    base, position, orientation = _base_fields(scenario)
    mass = float(base["mass_kg"])
    inertia = _finite_vector(base["inertia_diagonal_kg_m2"], 3, "base inertia")
    force = _finite_vector(base["external_force_world_n"], 3, "external force")
    torque = _finite_vector(base["external_torque_world_n_m"], 3, "external torque")
    shape = bullet.createCollisionShape(bullet.GEOM_SPHERE, radius=0.05, physicsClientId=client)
    body = bullet.createMultiBody(
        baseMass=mass,
        baseCollisionShapeIndex=shape,
        basePosition=position,
        baseOrientation=orientation,
        physicsClientId=client,
    )
    initial_linear = _finite_vector(base.get("initial_linear_velocity_world_m_s",
                                             [0.0, 0.0, 0.0]), 3,
                                    "initial base linear velocity")
    bullet.resetBaseVelocity(body, linearVelocity=initial_linear,
                             angularVelocity=[0.0, 0.0, 0.0], physicsClientId=client)
    bullet.changeDynamics(body, -1, localInertiaDiagonal=inertia, linearDamping=0.0,
                          angularDamping=0.0, physicsClientId=client)
    for _ in range(_steps(float(scenario["duration_s"]), fixed_step)):
        bullet.applyExternalForce(body, -1, force, [0.0, 0.0, 0.0], bullet.WORLD_FRAME,
                                  physicsClientId=client)
        bullet.applyExternalTorque(body, -1, torque, bullet.WORLD_FRAME, physicsClientId=client)
        bullet.stepSimulation(physicsClientId=client)
    next_position, next_orientation = bullet.getBasePositionAndOrientation(body, physicsClientId=client)
    linear, angular = bullet.getBaseVelocity(body, physicsClientId=client)
    return {
        "base_position_world_m": list(next_position),
        "base_orientation_xyzw": list(next_orientation),
        "base_linear_velocity_world_m_s": list(linear),
        "base_angular_velocity_world_rad_s": list(angular),
        "linear_momentum_world_kg_m_s": [mass * item for item in linear],
    }


def _run_one_joint(client: int, scenario: dict[str, Any], fixed_step: float) -> dict[str, Any]:
    base, position, orientation = _base_fields(scenario)
    joint = scenario["joint"]
    link = scenario["link"]
    joint_type = {"prismatic": bullet.JOINT_PRISMATIC, "revolute": bullet.JOINT_REVOLUTE}.get(joint["type"])
    if joint_type is None:
        raise ValueError("unsupported joint type")
    axis = _finite_vector(joint["axis_parent"], 3, "joint axis")
    parent_position = _finite_vector(joint["parent_frame_position_m"], 3, "joint frame")
    com = _finite_vector(link["center_of_mass_link_m"], 3, "link center of mass")
    base_mass = float(base["mass_kg"])
    link_mass = float(link["mass_kg"])
    body = bullet.createMultiBody(
        baseMass=base_mass,
        baseCollisionShapeIndex=-1,
        basePosition=position,
        baseOrientation=orientation,
        linkMasses=[link_mass],
        linkCollisionShapeIndices=[-1],
        linkVisualShapeIndices=[-1],
        linkPositions=[parent_position],
        linkOrientations=[[0.0, 0.0, 0.0, 1.0]],
        linkInertialFramePositions=[com],
        linkInertialFrameOrientations=[[0.0, 0.0, 0.0, 1.0]],
        linkParentIndices=[0],
        linkJointTypes=[joint_type],
        linkJointAxis=[axis],
        physicsClientId=client,
    )
    bullet.changeDynamics(body, -1, localInertiaDiagonal=_finite_vector(
        base["inertia_diagonal_kg_m2"], 3, "base inertia"), linearDamping=0.0,
        angularDamping=0.0, physicsClientId=client)
    bullet.changeDynamics(body, 0, localInertiaDiagonal=_finite_vector(
        link["inertia_diagonal_kg_m2"], 3, "link inertia"), linearDamping=0.0,
        angularDamping=0.0, jointDamping=0.0, physicsClientId=client)
    bullet.resetJointState(body, 0, float(joint["initial_position"]),
                           float(joint["initial_velocity"]), physicsClientId=client)
    bullet.setJointMotorControl2(body, 0, bullet.VELOCITY_CONTROL, force=0.0, physicsClientId=client)
    effort = float(joint["commanded_effort"])
    for _ in range(_steps(float(scenario["duration_s"]), fixed_step)):
        bullet.setJointMotorControl2(body, 0, bullet.TORQUE_CONTROL, force=effort,
                                    physicsClientId=client)
        bullet.stepSimulation(physicsClientId=client)
    next_position, next_orientation = bullet.getBasePositionAndOrientation(body, physicsClientId=client)
    base_linear, base_angular = bullet.getBaseVelocity(body, physicsClientId=client)
    joint_state = bullet.getJointState(body, 0, physicsClientId=client)
    link_state = bullet.getLinkState(body, 0, computeLinkVelocity=1, physicsClientId=client)
    total_linear = [base_mass * base_linear[index] + link_mass * link_state[6][index]
                    for index in range(3)]
    return {
        "base_position_world_m": list(next_position),
        "base_orientation_xyzw": list(next_orientation),
        "base_linear_velocity_world_m_s": list(base_linear),
        "base_angular_velocity_world_rad_s": list(base_angular),
        "joint_position": float(joint_state[0]),
        "joint_velocity": float(joint_state[1]),
        "link_center_of_mass_position_world_m": list(link_state[0]),
        "link_linear_velocity_world_m_s": list(link_state[6]),
        "total_linear_momentum_world_kg_m_s": total_linear,
    }


def _run_two_prismatic_contact(client: int, scenario: dict[str, Any], fixed_step: float) -> dict[str, Any]:
    base, position, orientation = _base_fields(scenario)
    raw_axes = scenario["joint_axes_parent"]
    if not isinstance(raw_axes, list) or len(raw_axes) != 2:
        raise ValueError("joint_axes_parent must contain two axes")
    axes = [_finite_vector(raw_axes[index], 3, f"joint axis {index}") for index in range(2)]
    offset = _finite_vector(scenario["second_joint_parent_frame_position_m"], 3,
                            "second joint frame")
    masses = _finite_vector(scenario["link_masses_kg"], 2, "link masses")
    inertia = _finite_vector(scenario["link_inertia_diagonal_kg_m2"], 3, "link inertia")
    efforts = _finite_vector(scenario["joint_efforts"], 2, "joint efforts")
    radius = float(scenario["terminal_collision_radius_m"])
    if radius <= 0.0 or not math.isfinite(radius):
        raise ValueError("terminal collision radius must be finite and positive")
    terminal_shape = bullet.createCollisionShape(bullet.GEOM_SPHERE, radius=radius,
                                                  physicsClientId=client)
    body = bullet.createMultiBody(
        baseMass=float(base["mass_kg"]),
        baseCollisionShapeIndex=-1,
        basePosition=position,
        baseOrientation=orientation,
        linkMasses=masses,
        linkCollisionShapeIndices=[-1, terminal_shape],
        linkVisualShapeIndices=[-1, -1],
        linkPositions=[[0.0, 0.0, 0.0], offset],
        linkOrientations=[[0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0, 1.0]],
        linkInertialFramePositions=[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
        linkInertialFrameOrientations=[[0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0, 1.0]],
        linkParentIndices=[0, 1],
        linkJointTypes=[bullet.JOINT_PRISMATIC, bullet.JOINT_PRISMATIC],
        linkJointAxis=axes,
        physicsClientId=client,
    )
    initial_linear = _finite_vector(base.get("initial_linear_velocity_world_m_s",
                                             [0.0, 0.0, 0.0]), 3,
                                    "initial base linear velocity")
    bullet.resetBaseVelocity(body, linearVelocity=initial_linear,
                             angularVelocity=[0.0, 0.0, 0.0], physicsClientId=client)
    bullet.changeDynamics(body, -1, localInertiaDiagonal=_finite_vector(
        base["inertia_diagonal_kg_m2"], 3, "base inertia"), linearDamping=0.0,
        angularDamping=0.0, physicsClientId=client)
    for link_index in range(2):
        bullet.changeDynamics(body, link_index, localInertiaDiagonal=inertia,
                              linearDamping=0.0, angularDamping=0.0, jointDamping=0.0,
                              lateralFriction=float(scenario["friction_coefficient"]),
                              physicsClientId=client)
        bullet.resetJointState(body, link_index, 0.0, 0.0, physicsClientId=client)
        bullet.setJointMotorControl2(body, link_index, bullet.VELOCITY_CONTROL, force=0.0,
                                    physicsClientId=client)
    support = scenario["support"]
    planes: list[int] = []
    if support["active"]:
        plane_specs = support["planes"] if "planes" in support else [{
            "normal_world": support["plane_normal_world"],
            "position_world_m": support["plane_position_world_m"],
        }]
        if not isinstance(plane_specs, list) or not plane_specs:
            raise ValueError("active support must declare at least one plane")
        for plane_index, plane_spec in enumerate(plane_specs):
            normal = _finite_vector(plane_spec["normal_world"], 3,
                                    f"support normal {plane_index}")
            plane_position = _finite_vector(plane_spec["position_world_m"], 3,
                                            f"support position {plane_index}")
            plane_shape = bullet.createCollisionShape(bullet.GEOM_PLANE, planeNormal=normal,
                                                      physicsClientId=client)
            plane = bullet.createMultiBody(baseMass=0.0, baseCollisionShapeIndex=plane_shape,
                                          basePosition=plane_position, physicsClientId=client)
            bullet.changeDynamics(plane, -1,
                                  lateralFriction=float(scenario["friction_coefficient"]),
                                  physicsClientId=client)
            planes.append(plane)
    maximum_contacts = 0
    accumulated_normal_impulse = 0.0
    accumulated_tangential_impulse = 0.0
    base_force = _finite_vector(base.get("external_force_world_n", [0.0, 0.0, 0.0]), 3,
                                "base external force")
    for _ in range(_steps(float(scenario["duration_s"]), fixed_step)):
        bullet.applyExternalForce(body, -1, base_force, [0.0, 0.0, 0.0], bullet.WORLD_FRAME,
                                  physicsClientId=client)
        for joint_index, effort in enumerate(efforts):
            bullet.setJointMotorControl2(body, joint_index, bullet.TORQUE_CONTROL, force=effort,
                                        physicsClientId=client)
        bullet.stepSimulation(physicsClientId=client)
        if planes:
            contacts = [contact for plane in planes for contact in
                        bullet.getContactPoints(bodyA=body, bodyB=plane, physicsClientId=client)]
            maximum_contacts = max(maximum_contacts, len(contacts))
            accumulated_normal_impulse += fixed_step * sum(float(contact[9]) for contact in contacts)
            accumulated_tangential_impulse += fixed_step * sum(
                math.hypot(float(contact[10]), float(contact[12])) for contact in contacts)
    base_position, base_orientation = bullet.getBasePositionAndOrientation(body, physicsClientId=client)
    base_linear, base_angular = bullet.getBaseVelocity(body, physicsClientId=client)
    joint_states = [bullet.getJointState(body, index, physicsClientId=client) for index in range(2)]
    terminal = bullet.getLinkState(body, 1, computeLinkVelocity=1, physicsClientId=client)
    return {
        "base_position_world_m": list(base_position),
        "base_orientation_xyzw": list(base_orientation),
        "base_linear_velocity_world_m_s": list(base_linear),
        "base_angular_velocity_world_rad_s": list(base_angular),
        "joint_positions": [float(state[0]) for state in joint_states],
        "joint_velocities": [float(state[1]) for state in joint_states],
        "terminal_link_position_world_m": list(terminal[0]),
        "terminal_link_linear_velocity_world_m_s": list(terminal[6]),
        "maximum_contact_count": maximum_contacts,
        "accumulated_normal_impulse_n_s": accumulated_normal_impulse,
        "accumulated_tangential_impulse_n_s": accumulated_tangential_impulse,
        "terminal_tangential_speed_after_m_s": math.hypot(float(terminal[6][1]),
                                                            float(terminal[6][2])),
    }


def run(protocol_path: pathlib.Path) -> dict[str, Any]:
    raw = protocol_path.read_bytes()
    protocol = json.loads(raw)
    if protocol.get("schema") != "worldmodel.independent-floating-articulated-scenarios.v1":
        raise ValueError("unsupported protocol schema")
    settings = protocol["engine_settings"]
    results: list[dict[str, Any]] = []
    for scenario in protocol["scenarios"]:
        client = bullet.connect(bullet.DIRECT)
        if client < 0:
            raise RuntimeError("PyBullet DIRECT connection failed")
        try:
            gravity = _finite_vector(scenario["gravity_world_m_s2"], 3, "gravity")
            fixed_step = _configure(client, settings, gravity)
            if scenario["kind"] == "free_base":
                measured = _run_free_base(client, scenario, fixed_step)
            elif scenario["kind"] == "one_joint":
                measured = _run_one_joint(client, scenario, fixed_step)
            elif scenario["kind"] == "two_prismatic_contact":
                measured = _run_two_prismatic_contact(client, scenario, fixed_step)
            else:
                raise ValueError("unsupported scenario kind")
            results.append({"scenario_id": scenario["scenario_id"], "measured": measured})
        finally:
            bullet.disconnect(physicsClientId=client)
    return {
        "schema": "worldmodel.independent-floating-articulated-results.v1",
        "protocol_identity": protocol["protocol_identity"],
        "protocol_sha256": hashlib.sha256(raw).hexdigest(),
        "engine": "PyBullet DIRECT",
        "engine_api_version": bullet.getAPIVersion(),
        "execution_authorized": False,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path)
    arguments = parser.parse_args()
    try:
        result = run(arguments.protocol)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print(json.dumps({"status": "unresolved", "error": str(error)}), file=sys.stderr)
        return 2
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
    if arguments.output is None:
        sys.stdout.write(encoded)
    else:
        arguments.output.write_text(encoded, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
