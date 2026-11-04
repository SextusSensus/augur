#!/usr/bin/env python3
"""Independent stateful PyBullet DIRECT plant for Round 625."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping

import pybullet as bullet


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def exact_fields(value: Any, fields: set[str]) -> bool:
    return isinstance(value, Mapping) and set(value) == fields


class Plant:
    def __init__(self, protocol: Mapping[str, Any], session_id: str, contact: bool) -> None:
        if protocol.get("schema") != "worldmodel.persistent-closed-loop-virtual-embodiment.v1":
            raise ValueError("unsupported protocol")
        if not session_id:
            raise ValueError("session_id must be nonempty")
        self.protocol = protocol
        self.session_id = session_id
        self.contact = contact
        self.last_sequence = -1
        self.client = bullet.connect(bullet.DIRECT)
        if self.client < 0:
            raise RuntimeError("PyBullet DIRECT connection failed")
        engine = protocol["engine_settings"]
        bullet.setPhysicsEngineParameter(
            fixedTimeStep=float(engine["fixed_time_step_s"]),
            numSolverIterations=int(engine["solver_iterations"]),
            deterministicOverlappingPairs=int(engine["deterministic_overlapping_pairs"]),
            numSubSteps=int(engine["num_sub_steps"]),
            physicsClientId=self.client,
        )
        bullet.setGravity(0.0, 0.0, 0.0, physicsClientId=self.client)
        embodiment = protocol["embodiment"]
        initial = protocol["episode"]["initial_state"]
        collision = -1
        if contact:
            collision = bullet.createCollisionShape(
                bullet.GEOM_SPHERE,
                radius=float(protocol["contact_variant"]["terminal_collision_radius_m"]),
                physicsClientId=self.client,
            )
        self.body = bullet.createMultiBody(
            baseMass=float(embodiment["base_mass_kg"]),
            baseCollisionShapeIndex=-1,
            basePosition=initial["base_position_world_m"],
            baseOrientation=initial["base_orientation_xyzw"],
            linkMasses=[float(embodiment["link_mass_kg"])],
            linkCollisionShapeIndices=[collision],
            linkVisualShapeIndices=[-1],
            linkPositions=[[0.0, 0.0, 0.0]],
            linkOrientations=[[0.0, 0.0, 0.0, 1.0]],
            linkInertialFramePositions=[[0.0, 0.0, 0.0]],
            linkInertialFrameOrientations=[[0.0, 0.0, 0.0, 1.0]],
            linkParentIndices=[0],
            linkJointTypes=[bullet.JOINT_PRISMATIC],
            linkJointAxis=[protocol["frames"]["joint_axis_parent"]],
            physicsClientId=self.client,
        )
        bullet.changeDynamics(
            self.body, -1,
            localInertiaDiagonal=embodiment["base_inertia_diagonal_kg_m2"],
            linearDamping=0.0, angularDamping=0.0,
            physicsClientId=self.client,
        )
        bullet.changeDynamics(
            self.body, 0,
            localInertiaDiagonal=embodiment["link_inertia_diagonal_kg_m2"],
            linearDamping=0.0, angularDamping=0.0, jointDamping=0.0,
            lateralFriction=float(protocol["contact_variant"]["friction_coefficient"]),
            physicsClientId=self.client,
        )
        bullet.resetBaseVelocity(
            self.body,
            linearVelocity=initial["base_linear_velocity_world_m_s"],
            angularVelocity=initial["base_angular_velocity_world_rad_s"],
            physicsClientId=self.client,
        )
        bullet.resetJointState(
            self.body, 0, float(initial["joint_position_m"]),
            float(initial["joint_velocity_m_s"]), physicsClientId=self.client,
        )
        bullet.setJointMotorControl2(
            self.body, 0, bullet.VELOCITY_CONTROL, force=0.0,
            physicsClientId=self.client,
        )
        self.plane = -1
        if contact:
            contact_spec = protocol["contact_variant"]
            plane_shape = bullet.createCollisionShape(
                bullet.GEOM_PLANE, planeNormal=[-1.0, 0.0, 0.0],
                physicsClientId=self.client,
            )
            self.plane = bullet.createMultiBody(
                baseMass=0.0, baseCollisionShapeIndex=plane_shape,
                basePosition=[float(contact_spec["support_plane_x_m"]), 0.0, 0.0],
                physicsClientId=self.client,
            )
            bullet.changeDynamics(
                self.plane, -1,
                lateralFriction=float(contact_spec["friction_coefficient"]),
                physicsClientId=self.client,
            )

    def close(self) -> None:
        if self.client >= 0:
            bullet.disconnect(physicsClientId=self.client)
            self.client = -1

    def state(self) -> dict[str, Any]:
        position, orientation = bullet.getBasePositionAndOrientation(self.body, physicsClientId=self.client)
        linear, angular = bullet.getBaseVelocity(self.body, physicsClientId=self.client)
        joint = bullet.getJointState(self.body, 0, physicsClientId=self.client)
        link = bullet.getLinkState(self.body, 0, computeLinkVelocity=1, physicsClientId=self.client)
        state = {
            "base_position_world_m": list(position),
            "base_orientation_xyzw": list(orientation),
            "base_linear_velocity_world_m_s": list(linear),
            "base_angular_velocity_world_rad_s": list(angular),
            "joint_position_m": float(joint[0]),
            "joint_velocity_m_s": float(joint[1]),
            "terminal_position_world_m": list(link[0]),
            "terminal_linear_velocity_world_m_s": list(link[6]),
        }
        return {**state, "state_identity": digest(state)}

    def step(self, request: Mapping[str, Any]) -> dict[str, Any]:
        fields = {
            "op", "protocol_identity", "session_id", "sequence", "decision_id",
            "effort_n", "duration_s", "prior_state_identity",
            "virtual_dispatch_authorized", "physical_execution_authorized",
        }
        if not exact_fields(request, fields):
            raise ValueError("step schema")
        if request["protocol_identity"] != self.protocol["protocol_identity"]:
            raise ValueError("protocol identity")
        if request["session_id"] != self.session_id:
            raise ValueError("session identity")
        sequence = request["sequence"]
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence != self.last_sequence + 1:
            raise ValueError("sequence")
        if request["prior_state_identity"] != self.state()["state_identity"]:
            raise ValueError("prior state lineage")
        if request["virtual_dispatch_authorized"] is not True or request["physical_execution_authorized"] is not False:
            raise ValueError("authority")
        effort = request["effort_n"]
        duration = request["duration_s"]
        episode = self.protocol["episode"]
        limit = self.protocol["embodiment"]["joint_effort_abs_max_n"]
        if not finite(effort) or abs(float(effort)) > float(limit):
            raise ValueError("effort")
        if not finite(duration) or abs(float(duration) - float(episode["step_duration_s"])) > 1e-15:
            raise ValueError("duration")
        fixed = float(self.protocol["engine_settings"]["fixed_time_step_s"])
        steps = round(float(duration) / fixed)
        if steps <= 0 or abs(steps * fixed - float(duration)) > 1e-12:
            raise ValueError("nonintegral duration")
        accumulated_normal_impulse = 0.0
        maximum_contacts = 0
        for _ in range(steps):
            bullet.setJointMotorControl2(
                self.body, 0, bullet.TORQUE_CONTROL, force=float(effort),
                physicsClientId=self.client,
            )
            bullet.stepSimulation(physicsClientId=self.client)
            if self.plane >= 0:
                contacts = bullet.getContactPoints(
                    bodyA=self.body, bodyB=self.plane, physicsClientId=self.client,
                )
                maximum_contacts = max(maximum_contacts, len(contacts))
                accumulated_normal_impulse += fixed * sum(float(item[9]) for item in contacts)
        measured = self.state()
        self.last_sequence = sequence
        outcome = {
            "schema": "worldmodel.stateful-pybullet-outcome.v1",
            "protocol_identity": self.protocol["protocol_identity"],
            "session_id": self.session_id,
            "sequence": sequence,
            "decision_id": str(request["decision_id"]),
            "accepted": True,
            "commanded_effort_n": float(effort),
            "maximum_contact_count": maximum_contacts,
            "accumulated_normal_impulse_n_s": accumulated_normal_impulse,
            "measured_state": measured,
            "engine": "PyBullet DIRECT",
            "engine_api_version": bullet.getAPIVersion(),
            "physical_execution_authorized": False,
        }
        return {**outcome, "outcome_identity": digest(outcome)}


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    arguments = parser.parse_args()
    try:
        protocol = json.loads(arguments.protocol.read_text(encoding="utf-8"))
    except Exception as error:
        respond({"status": "fatal", "error": f"protocol:{type(error).__name__}"})
        return 2
    plant: Plant | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > 32768:
                raise ValueError("oversized request")
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("request schema")
            op = request.get("op")
            if op == "initialize":
                if plant is not None or set(request) != {"op", "protocol_identity", "session_id", "contact"}:
                    raise ValueError("initialize schema")
                if request["protocol_identity"] != protocol["protocol_identity"] or not isinstance(request["contact"], bool):
                    raise ValueError("initialize identity")
                plant = Plant(protocol, str(request["session_id"]), bool(request["contact"]))
                respond({
                    "status": "ready", "protocol_identity": protocol["protocol_identity"],
                    "session_id": plant.session_id, "contact": plant.contact,
                    "state": plant.state(), "engine": "PyBullet DIRECT",
                    "physical_execution_authorized": False,
                })
            elif op == "state":
                if plant is None or set(request) != {"op"}:
                    raise ValueError("state schema")
                respond({"status": "ok", "state": plant.state(), "physical_execution_authorized": False})
            elif op == "step":
                if plant is None:
                    raise ValueError("not initialized")
                respond({"status": "ok", "outcome": plant.step(request)})
            elif op == "shutdown":
                if plant is None or set(request) != {"op"}:
                    raise ValueError("shutdown schema")
                plant.close()
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (ValueError, TypeError, KeyError, RuntimeError, json.JSONDecodeError) as error:
            respond({
                "status": "refused", "error": str(error), "state_advanced": False,
                "physical_execution_authorized": False,
            })
    if plant is not None:
        plant.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
