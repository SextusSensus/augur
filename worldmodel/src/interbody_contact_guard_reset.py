from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.validated_interval_dependency_kernel import Interval, down, up

GATE4_IDENTITY = "0a0367fe9b9081a1c013c77ab8acf1a2e6ba7a297736f06b3ad933d51e5ed48c"


class InterbodyContactGuardResetError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise InterbodyContactGuardResetError("JSON root differs")
    return value


def _verified_gate4(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round653.environment-contact-guard-reset-evidence.v1"
        or value.get("gate") != 4
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE4_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("continuous_containment_claimed") is not False
        or value.get("physical_execution_authorized") is not False
    ):
        raise InterbodyContactGuardResetError("Gate 4 evidence differs")
    return value


def _expected_policy() -> dict[str, Any]:
    return {
        "schema": "worldmodel.interbody-guard-reset-policy.v1",
        "policy_id": "round653-two-prismatic-bodies-planar-impact",
        "gate_4_evidence_identity": GATE4_IDENTITY,
        "event_window_s": [0.0, 0.002],
        "event_time_tolerance_s": 1e-12,
        "maximum_bisection_iterations": 64,
        "body_a": {"center_m": [0.0, 0.2, 0.3], "linear_velocity_m_s": [1.0, 0.2, -0.1], "mass_kg": 2.0},
        "body_b": {"center_m": [0.201, 0.2, 0.3], "linear_velocity_m_s": [0.0, 0.0, 0.0], "mass_kg": 3.0},
        "body_a_constant_world_force_n": [4.0, 0.5, -0.2],
        "uncertainty_axes": {
            "rigid_center_x_offset_m": [-2e-7, 2e-7],
            "rigid_center_y_offset_m": [-2e-7, 2e-7],
            "rigid_center_z_offset_m": [-5e-9, 5e-9],
            "rigid_normal_velocity_offset_m_s": [-2e-4, 2e-4],
            "actuator_gain": [0.98, 1.02],
        },
        "normal_velocity_direction": [1.0, 0.0, 0.0],
        "contact": {"type": "parallel_planar_faces_on_prismatic_normal_axis", "unit_normal_a_to_b": [1.0, 0.0, 0.0], "clearance_m": 0.2},
        "reset": {"law": "frictionless_two_body_newton_impact", "coefficient_of_restitution": 0.1},
        "modalities": {"image_input": False, "image_output": False, "video_input": False, "video_output": False},
        "authority": AUTHORITY,
    }


def _scale(value: Interval, scalar: float) -> Interval:
    return value.mul(Interval(scalar, scalar))


def _guard_at(policy: dict[str, Any], time_s: float) -> Interval:
    axes = policy["uncertainty_axes"]
    xa = Interval(
        policy["body_a"]["center_m"][0] + axes["rigid_center_x_offset_m"][0],
        policy["body_a"]["center_m"][0] + axes["rigid_center_x_offset_m"][1],
    )
    va = Interval(
        policy["body_a"]["linear_velocity_m_s"][0] + axes["rigid_normal_velocity_offset_m_s"][0],
        policy["body_a"]["linear_velocity_m_s"][0] + axes["rigid_normal_velocity_offset_m_s"][1],
    )
    aa = _scale(Interval(*axes["actuator_gain"]), policy["body_a_constant_world_force_n"][0] / policy["body_a"]["mass_kg"])
    t = Interval(time_s, time_s)
    xa_t = xa.add(va.mul(t)).add(_scale(aa.mul(t.square()), 0.5))
    xb = policy["body_b"]["center_m"][0]
    clearance = policy["contact"]["clearance_m"]
    return Interval(xb - clearance, xb - clearance).sub(xa_t)


def _isolate_event(policy: dict[str, Any]) -> tuple[Interval, dict[str, Any]]:
    start, end = policy["event_window_s"]
    first = _guard_at(policy, start)
    last = _guard_at(policy, end)
    if first.lower <= 0.0 or last.upper >= 0.0:
        raise InterbodyContactGuardResetError("event window does not bracket every trajectory")
    count = policy["maximum_bisection_iterations"]
    early_safe, early_crossed = start, end
    for _ in range(count):
        middle = 0.5 * (early_safe + early_crossed)
        if _guard_at(policy, middle).lower > 0.0:
            early_safe = middle
        else:
            early_crossed = middle
    late_uncrossed, late_past = start, end
    for _ in range(count):
        middle = 0.5 * (late_uncrossed + late_past)
        if _guard_at(policy, middle).upper >= 0.0:
            late_uncrossed = middle
        else:
            late_past = middle
    event = Interval(down(early_safe), up(late_past))
    return event, {
        "window_start_gap_interval_m": first.as_list(),
        "window_end_gap_interval_m": last.as_list(),
        "earliest_pre_event_gap_interval_m": _guard_at(policy, early_safe).as_list(),
        "earliest_post_boundary_gap_interval_m": _guard_at(policy, early_crossed).as_list(),
        "latest_pre_boundary_gap_interval_m": _guard_at(policy, late_uncrossed).as_list(),
        "latest_post_event_gap_interval_m": _guard_at(policy, late_past).as_list(),
        "bisection_iterations_per_boundary": count,
    }


def compile_interbody_contact_guard_reset(gate4_path: Path, policy_path: Path) -> dict[str, Any]:
    _verified_gate4(gate4_path)
    policy = _load(policy_path)
    if policy != _expected_policy():
        raise InterbodyContactGuardResetError("interbody guard/reset policy differs")
    event, isolation = _isolate_event(policy)
    axes = policy["uncertainty_axes"]
    gain = Interval(*axes["actuator_gain"])
    positions: list[Interval] = []
    velocity_a: list[Interval] = []
    for i, offset_name in enumerate(("rigid_center_x_offset_m", "rigid_center_y_offset_m", "rigid_center_z_offset_m")):
        p = Interval(policy["body_a"]["center_m"][i] + axes[offset_name][0], policy["body_a"]["center_m"][i] + axes[offset_name][1])
        v = Interval(policy["body_a"]["linear_velocity_m_s"][i], policy["body_a"]["linear_velocity_m_s"][i])
        if i == 0:
            v = v.add(Interval(*axes["rigid_normal_velocity_offset_m_s"]))
        a = _scale(gain, policy["body_a_constant_world_force_n"][i] / policy["body_a"]["mass_kg"])
        positions.append(p.add(v.mul(event)).add(_scale(a.mul(event.square()), 0.5)))
        velocity_a.append(v.add(a.mul(event)))
    contact_x = policy["body_b"]["center_m"][0] - policy["contact"]["clearance_m"]
    positions[0] = Interval(contact_x, contact_x)
    m1, m2 = policy["body_a"]["mass_kg"], policy["body_b"]["mass_kg"]
    restitution = policy["reset"]["coefficient_of_restitution"]
    va_normal_after = _scale(velocity_a[0], (m1 - restitution * m2) / (m1 + m2))
    vb_normal_after = _scale(velocity_a[0], (1.0 + restitution) * m1 / (m1 + m2))
    impulse = _scale(velocity_a[0], (1.0 + restitution) * m1 * m2 / (m1 + m2))
    reduced_mass = m1 * m2 / (m1 + m2)
    dissipated = _scale(velocity_a[0].square(), 0.5 * reduced_mass * (1.0 - restitution * restitution))
    relative_after = vb_normal_after.sub(va_normal_after)
    if velocity_a[0].lower <= 0.0 or relative_after.lower <= 0.0 or impulse.lower <= 0.0:
        raise InterbodyContactGuardResetError("two-body reset sign certificate failed")
    if event.upper - event.lower > 1e-6:
        raise InterbodyContactGuardResetError("event uncertainty exceeds frozen budget")
    body_b_position = [Interval(x, x) for x in policy["body_b"]["center_m"]]
    body_b_velocity = [Interval(0.0, 0.0), Interval(0.0, 0.0), Interval(0.0, 0.0)]
    post_a_velocity = [va_normal_after, velocity_a[1], velocity_a[2]]
    post_b_velocity = [vb_normal_after, body_b_velocity[1], body_b_velocity[2]]
    result = {
        "schema": "worldmodel.interbody-contact-guard-reset-certificate.v1",
        "status": "single_interbody_transition_enclosed",
        "gate_4_evidence_identity": GATE4_IDENTITY,
        "policy_id": policy["policy_id"],
        "uncertainty_dimension": 5,
        "named_symbols_preserved": sorted(axes),
        "event_time_interval_s": event.as_list(),
        "event_time_interval_width_s": event.upper - event.lower,
        "guard_isolation": isolation,
        "pre_reset_state_enclosure": {
            "body_a_center_interval_m": [x.as_list() for x in positions],
            "body_a_linear_velocity_interval_m_s": [x.as_list() for x in velocity_a],
            "body_b_center_interval_m": [x.as_list() for x in body_b_position],
            "body_b_linear_velocity_interval_m_s": [x.as_list() for x in body_b_velocity],
        },
        "post_reset_state_enclosure": {
            "body_a_center_interval_m": [x.as_list() for x in positions],
            "body_a_linear_velocity_interval_m_s": [x.as_list() for x in post_a_velocity],
            "body_b_center_interval_m": [x.as_list() for x in body_b_position],
            "body_b_linear_velocity_interval_m_s": [x.as_list() for x in post_b_velocity],
        },
        "normal_impulse_interval_n_s": impulse.as_list(),
        "normal_energy_dissipated_interval_j": dissipated.as_list(),
        "post_reset_relative_separation_velocity_interval_m_s": relative_after.as_list(),
        "strictly_closing_before_reset": True,
        "strictly_separating_after_reset": True,
        "interbody_guard_isolated": True,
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
    result["interbody_contact_guard_reset_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result
