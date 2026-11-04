"""Matched structured trials for the mechanism-valid PyBullet substrate audit."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError


@dataclass(frozen=True, slots=True)
class SubstrateParameters:
    name: str
    object_mass_kg: float = 0.22
    object_side_m: float = 0.08
    pusher_radius_m: float = 0.035
    lateral_friction: float = 0.55
    restitution: float = 0.0
    linear_damping: float = 0.04
    angular_damping: float = 0.04
    contact_stiffness_n_m: float = 10_000.0
    contact_damping_n_s_m: float = 50.0
    command_latency_substeps: int = 0
    actuator_gain: float = 1.0

    def payload(self) -> dict[str, Any]:
        return {
            "object_mass_kg": self.object_mass_kg,
            "object_side_m": self.object_side_m,
            "pusher_radius_m": self.pusher_radius_m,
            "lateral_friction": self.lateral_friction,
            "restitution": self.restitution,
            "linear_damping": self.linear_damping,
            "angular_damping": self.angular_damping,
            "contact_stiffness_n_m": self.contact_stiffness_n_m,
            "contact_damping_n_s_m": self.contact_damping_n_s_m,
            "command_latency_substeps": self.command_latency_substeps,
            "actuator_gain": self.actuator_gain,
        }


@dataclass(frozen=True, slots=True)
class SubstrateTrial:
    trial_id: str
    seed: int
    regime: str
    initial_robot_position_m: tuple[float, float]
    initial_object_position_m: tuple[float, float]
    phases: tuple[dict[str, Any], ...]

    @property
    def final_object_position(self) -> np.ndarray:
        return np.asarray(self.phases[-1]["state"]["object_position_m"], dtype=np.float64)


class SubstrateClient:
    def __init__(self, script: Path) -> None:
        if not script.is_file():
            raise ContractValidationError("mechanism substrate bridge is missing")
        self.process = subprocess.Popen(
            [sys.executable, str(script.resolve())], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1,
        )

    def request(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if self.process.stdin is None or self.process.stdout is None:
            raise ContractValidationError("mechanism substrate streams are unavailable")
        self.process.stdin.write(json.dumps(dict(payload), allow_nan=False) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise ContractValidationError(f"mechanism substrate terminated: {stderr.strip()}")
        try:
            result = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ContractValidationError("mechanism substrate returned malformed JSON") from exc
        if not isinstance(result, dict) or result.get("ok") is not True:
            raise ContractValidationError(f"mechanism substrate refused request: {result}")
        return result

    def raw_line(self, line: str) -> dict[str, Any]:
        if self.process.stdin is None or self.process.stdout is None:
            raise ContractValidationError("mechanism substrate streams are unavailable")
        self.process.stdin.write(line + "\n"); self.process.stdin.flush()
        result = json.loads(self.process.stdout.readline())
        if result.get("ok") is True:
            raise ContractValidationError("malformed raw request unexpectedly produced a target")
        raise ContractValidationError(str(result.get("error", "raw request refused")))

    def close(self) -> None:
        if self.process.poll() is None:
            try:
                self.request({"op": "shutdown"})
            finally:
                self.process.wait(timeout=10)


def regimes() -> dict[str, SubstrateParameters]:
    return {
        "nominal": SubstrateParameters("nominal"),
        "mass_low": SubstrateParameters("mass_low", object_mass_kg=0.10),
        "mass_high": SubstrateParameters("mass_high", object_mass_kg=0.50),
        "friction_low": SubstrateParameters("friction_low", lateral_friction=0.10),
        "friction_high": SubstrateParameters("friction_high", lateral_friction=1.10),
        "compliance_low": SubstrateParameters("compliance_low", contact_stiffness_n_m=1_500.0),
        "compliance_high": SubstrateParameters("compliance_high", contact_stiffness_n_m=40_000.0),
        "damping_low": SubstrateParameters("damping_low", linear_damping=0.01),
        "damping_high": SubstrateParameters("damping_high", linear_damping=0.35),
        "geometry_small": SubstrateParameters("geometry_small", object_side_m=0.06),
        "geometry_large": SubstrateParameters("geometry_large", object_side_m=0.11),
        "latency_low": SubstrateParameters("latency_low", command_latency_substeps=0),
        "latency_high": SubstrateParameters("latency_high", command_latency_substeps=18),
        "gain_low": SubstrateParameters("gain_low", actuator_gain=0.70),
        "gain_high": SubstrateParameters("gain_high", actuator_gain=1.25),
    }


def trial_commands(seed: int) -> tuple[tuple[str, tuple[float, float], float], ...]:
    rng = np.random.default_rng(seed)
    lateral = float(rng.uniform(-0.006, 0.006))
    pulse_y = float(rng.uniform(-0.035, 0.035))
    return (
        ("settle", (0.0, 0.0), 0.5),
        ("approach", (0.50, lateral), 0.3),
        ("pulse", (0.80, pulse_y), 0.2),
        ("coast", (0.0, 0.0), 0.6),
    )


def run_trial(
    client: SubstrateClient, *, seed: int, parameters: SubstrateParameters,
    trial_id: str,
) -> tuple[SubstrateTrial, dict[str, Any]]:
    rng = np.random.default_rng(seed)
    object_position = (0.0, float(rng.uniform(-0.01, 0.01)))
    robot_position = (-0.25, object_position[1])
    initialized = client.request({
        "op": "init", "robot_position_m": list(robot_position),
        "object_position_m": list(object_position), **parameters.payload(),
        "max_speed_m_s": 1.5, "workspace_half_extent_m": 2.0,
    })
    expected = {
        "protocol": "worldmodel-mechanism-jsonl/1.0", "engine": "PyBullet",
        "fixed_dt_s": 1 / 240, "gravity_m_s2": -9.81,
        "support_plane": True, "persistent_object_velocity": True,
    }
    if any(initialized.get(key) != value for key, value in expected.items()):
        raise ContractValidationError("mechanism substrate initialization contract differs")
    phases = []
    for name, velocity, duration in trial_commands(seed):
        response = client.request({"op": "step", "velocity_m_s": list(velocity), "duration_s": duration})
        if response.get("status") != "ok" or response.get("protocol") != expected["protocol"]:
            raise ContractValidationError("mechanism substrate step response differs")
        phases.append({"phase": name, **response})
    return SubstrateTrial(trial_id, seed, parameters.name, robot_position, object_position, tuple(phases)), initialized


def trial_metrics(trial: SubstrateTrial) -> dict[str, Any]:
    pulse = next(phase for phase in trial.phases if phase["phase"] == "pulse")
    coast = next(phase for phase in trial.phases if phase["phase"] == "coast")
    pulse_speed = float(np.linalg.norm(pulse["state"]["object_linear_velocity_m_s"][:2]))
    terminal_speed = float(np.linalg.norm(coast["state"]["object_linear_velocity_m_s"][:2]))
    pulse_object = np.asarray(pulse["state"]["object_position_m"])
    final_object = np.asarray(coast["state"]["object_position_m"])
    contacts = [phase for phase in trial.phases if phase["contact"]["occurred"]]
    first_contact = min(
        (phase["physics_steps"] - phase["fixed_steps"] + phase["contact"]["first_contact_substep"] for phase in contacts),
        default=None,
    )
    return {
        "final_object_position_m": final_object.tolist(),
        "pulse_object_speed_m_s": pulse_speed,
        "terminal_object_speed_m_s": terminal_speed,
        "coast_displacement_m": float(np.linalg.norm(final_object - pulse_object)),
        "first_contact_physics_step": first_contact,
        "peak_normal_force_n": max(phase["contact"]["peak_normal_force_n"] for phase in trial.phases),
        "normal_impulse_n_s": sum(phase["contact"]["normal_impulse_n_s"] for phase in trial.phases),
        "maximum_penetration_m": max(phase["contact"]["maximum_penetration_m"] for phase in trial.phases),
        "maximum_kinetic_energy_j": max(phase["maximum_kinetic_energy_j"] for phase in trial.phases),
        "pulse_realized_robot_displacement_m": float(np.linalg.norm(pulse["command"]["realized_displacement_m"])),
        "contact_phases": sum(phase["contact"]["occurred"] for phase in trial.phases),
    }


def validate_trace(trial: SubstrateTrial) -> None:
    previous_steps = 0; previous_time = 0.0
    for phase in trial.phases:
        if phase["physics_steps"] <= previous_steps or phase["time_s"] <= previous_time:
            raise ContractValidationError("substrate trace time or step count is not increasing")
        previous_steps, previous_time = phase["physics_steps"], phase["time_s"]
        values = (
            *phase["state"]["robot_position_m"], *phase["state"]["object_position_m"],
            *phase["state"]["object_linear_velocity_m_s"], *phase["state"]["object_angular_velocity_rad_s"],
            phase["contact"]["peak_normal_force_n"], phase["contact"]["normal_impulse_n_s"],
            phase["contact"]["maximum_penetration_m"], phase["kinetic_energy_j"], phase["maximum_kinetic_energy_j"],
        )
        if not all(math.isfinite(float(value)) for value in values) or any(float(value) < 0 for value in (
            phase["contact"]["peak_normal_force_n"], phase["contact"]["normal_impulse_n_s"],
            phase["contact"]["maximum_penetration_m"], phase["kinetic_energy_j"], phase["maximum_kinetic_energy_j"],
        )):
            raise ContractValidationError("substrate trace contains invalid physics values")
        if not phase["contact"]["occurred"] and (phase["contact"]["peak_normal_force_n"] != 0 or phase["contact"]["normal_impulse_n_s"] != 0):
            raise ContractValidationError("non-contact phase reports contact force or impulse")


__all__ = [
    "SubstrateClient", "SubstrateParameters", "SubstrateTrial", "regimes",
    "run_trial", "trial_commands", "trial_metrics", "validate_trace",
]
