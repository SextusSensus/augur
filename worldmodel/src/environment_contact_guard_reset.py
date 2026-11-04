from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.validated_interval_dependency_kernel import Interval, down, up

GATE3_IDENTITY = "d0da3a202aa41b3c683d9b2e95c59194e7bd6dd448e7eaf825bcab2c98e82285"


class EnvironmentContactGuardResetError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise EnvironmentContactGuardResetError("JSON root differs")
    return value


def _verified_gate3(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round653.smooth-separated-taylor-flow-evidence.v1"
        or value.get("gate") != 3
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE3_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("continuous_containment_claimed") is not False
        or value.get("physical_execution_authorized") is not False
    ):
        raise EnvironmentContactGuardResetError("Gate 3 evidence differs")
    return value


def _expected_policy() -> dict[str, Any]:
    axes = {
        "rigid_center_x_offset_m": [-2e-7, 2e-7],
        "rigid_center_y_offset_m": [-2e-7, 2e-7],
        "rigid_center_z_offset_m": [-5e-9, 5e-9],
        "rigid_normal_velocity_offset_m_s": [-2e-4, 2e-4],
        "actuator_gain": [0.98, 1.02],
    }
    return {
        "schema": "worldmodel.environment-guard-reset-policy.v1",
        "policy_id": "round653-rigid-sphere-plane-impact-control",
        "gate_3_evidence_identity": GATE3_IDENTITY,
        "event_window_s": [0.0, 0.002],
        "event_time_tolerance_s": 1e-12,
        "maximum_bisection_iterations": 64,
        "nominal_state": {"center_m": [0.5, 0.5, 0.101], "linear_velocity_m_s": [1.0, -0.5, -1.0]},
        "rigid_body": {"mass_kg": 2.0, "radius_m": 0.1},
        "constant_world_force_n": [2.0, -1.0, -4.0],
        "uncertainty_axes": axes,
        "normal_velocity_direction": [0.0, 0.0, 1.0],
        "environment_plane": {"unit_normal": [0.0, 0.0, 1.0], "plane_offset_m": 0.0},
        "reset": {"law": "frictionless_newton_impact", "coefficient_of_restitution": 0.2},
        "modalities": {"image_input": False, "image_output": False, "video_input": False, "video_output": False},
        "authority": AUTHORITY,
    }


def _scale(value: Interval, scalar: float) -> Interval:
    return value.mul(Interval(scalar, scalar))


def _guard_at(policy: dict[str, Any], time_s: float) -> Interval:
    axes = policy["uncertainty_axes"]
    z = Interval(
        policy["nominal_state"]["center_m"][2] + axes["rigid_center_z_offset_m"][0],
        policy["nominal_state"]["center_m"][2] + axes["rigid_center_z_offset_m"][1],
    )
    velocity = Interval(
        policy["nominal_state"]["linear_velocity_m_s"][2] + axes["rigid_normal_velocity_offset_m_s"][0],
        policy["nominal_state"]["linear_velocity_m_s"][2] + axes["rigid_normal_velocity_offset_m_s"][1],
    )
    acceleration = _scale(
        Interval(*axes["actuator_gain"]),
        policy["constant_world_force_n"][2] / policy["rigid_body"]["mass_kg"],
    )
    t = Interval(time_s, time_s)
    position = z.add(velocity.mul(t)).add(_scale(acceleration.mul(t.square()), 0.5))
    return position.sub(Interval(policy["rigid_body"]["radius_m"], policy["rigid_body"]["radius_m"]))


def _isolate_event(policy: dict[str, Any]) -> tuple[Interval, dict[str, Any]]:
    start, end = policy["event_window_s"]
    at_start = _guard_at(policy, start)
    at_end = _guard_at(policy, end)
    if at_start.lower <= 0.0 or at_end.upper >= 0.0:
        raise EnvironmentContactGuardResetError("event window does not bracket every trajectory")

    iterations = policy["maximum_bisection_iterations"]
    earliest_safe, earliest_possible = start, end
    for _ in range(iterations):
        middle = 0.5 * (earliest_safe + earliest_possible)
        if _guard_at(policy, middle).lower > 0.0:
            earliest_safe = middle
        else:
            earliest_possible = middle

    latest_possible, latest_past = start, end
    for _ in range(iterations):
        middle = 0.5 * (latest_possible + latest_past)
        if _guard_at(policy, middle).upper >= 0.0:
            latest_possible = middle
        else:
            latest_past = middle

    event = Interval(down(earliest_safe), up(latest_past))
    if event.upper - event.lower <= 0.0:
        raise EnvironmentContactGuardResetError("empty event enclosure")
    return event, {
        "window_start_gap_interval_m": at_start.as_list(),
        "window_end_gap_interval_m": at_end.as_list(),
        "earliest_pre_event_gap_interval_m": _guard_at(policy, earliest_safe).as_list(),
        "earliest_post_boundary_gap_interval_m": _guard_at(policy, earliest_possible).as_list(),
        "latest_pre_boundary_gap_interval_m": _guard_at(policy, latest_possible).as_list(),
        "latest_post_event_gap_interval_m": _guard_at(policy, latest_past).as_list(),
        "bisection_iterations_per_boundary": iterations,
    }


def compile_environment_contact_guard_reset(gate3_path: Path, policy_path: Path) -> dict[str, Any]:
    _verified_gate3(gate3_path)
    policy = _load(policy_path)
    if policy != _expected_policy():
        raise EnvironmentContactGuardResetError("environment guard/reset policy differs")

    event_time, isolation = _isolate_event(policy)
    axes = policy["uncertainty_axes"]
    time = event_time
    gain = Interval(*axes["actuator_gain"])
    positions: list[Interval] = []
    pre_velocity: list[Interval] = []
    for index in range(3):
        offset_name = ("rigid_center_x_offset_m", "rigid_center_y_offset_m", "rigid_center_z_offset_m")[index]
        position = Interval(
            policy["nominal_state"]["center_m"][index] + axes[offset_name][0],
            policy["nominal_state"]["center_m"][index] + axes[offset_name][1],
        )
        velocity = Interval(
            policy["nominal_state"]["linear_velocity_m_s"][index],
            policy["nominal_state"]["linear_velocity_m_s"][index],
        )
        if index == 2:
            velocity = velocity.add(Interval(*axes["rigid_normal_velocity_offset_m_s"]))
        acceleration = _scale(gain, policy["constant_world_force_n"][index] / policy["rigid_body"]["mass_kg"])
        positions.append(position.add(velocity.mul(time)).add(_scale(acceleration.mul(time.square()), 0.5)))
        pre_velocity.append(velocity.add(acceleration.mul(time)))

    contact_height = policy["environment_plane"]["plane_offset_m"] + policy["rigid_body"]["radius_m"]
    positions[2] = Interval(contact_height, contact_height)
    restitution = policy["reset"]["coefficient_of_restitution"]
    post_velocity = [pre_velocity[0], pre_velocity[1], _scale(pre_velocity[2], -restitution)]
    mass = policy["rigid_body"]["mass_kg"]
    normal_impulse = _scale(pre_velocity[2], -(1.0 + restitution) * mass)
    pre_normal_energy = _scale(pre_velocity[2].square(), 0.5 * mass)
    post_normal_energy = _scale(post_velocity[2].square(), 0.5 * mass)
    dissipated_energy = pre_normal_energy.sub(post_normal_energy)

    monotone_velocity = pre_velocity[2]
    if monotone_velocity.upper >= 0.0 or normal_impulse.lower <= 0.0 or post_velocity[2].lower <= 0.0:
        raise EnvironmentContactGuardResetError("reset sign certificate failed")
    if event_time.upper - event_time.lower > 1e-6:
        raise EnvironmentContactGuardResetError("event uncertainty exceeds frozen budget")

    result = {
        "schema": "worldmodel.environment-contact-guard-reset-certificate.v1",
        "status": "single_environment_transition_enclosed",
        "gate_3_evidence_identity": GATE3_IDENTITY,
        "policy_id": policy["policy_id"],
        "uncertainty_dimension": 5,
        "named_symbols_preserved": sorted(axes),
        "event_time_interval_s": event_time.as_list(),
        "event_time_interval_width_s": event_time.upper - event_time.lower,
        "guard_isolation": isolation,
        "pre_reset_state_enclosure": {
            "center_interval_m": [value.as_list() for value in positions],
            "linear_velocity_interval_m_s": [value.as_list() for value in pre_velocity],
        },
        "post_reset_state_enclosure": {
            "center_interval_m": [value.as_list() for value in positions],
            "linear_velocity_interval_m_s": [value.as_list() for value in post_velocity],
        },
        "normal_impulse_interval_n_s": normal_impulse.as_list(),
        "normal_energy_dissipated_interval_j": dissipated_energy.as_list(),
        "strictly_incoming_before_reset": True,
        "strictly_separating_after_reset": True,
        "environment_guard_isolated": True,
        "reset_map_enclosed": True,
        "single_hybrid_transition_enclosed": True,
        "continuous_hybrid_reachability_executed": False,
        "continuous_containment_claimed": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["environment_contact_guard_reset_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
