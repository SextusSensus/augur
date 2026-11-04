from __future__ import annotations

import copy
import hashlib
import json
import math
import random
import subprocess
import sys
import tempfile
from decimal import Decimal, getcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.environment_contact_guard_reset import (
    EnvironmentContactGuardResetError,
    compile_environment_contact_guard_reset,
)
from src.nonlocal_tetrahedral_chain_contract import canonical

GATE3 = ROOT / "data/round-653-smooth-separated-taylor-flow-evidence.json"
POLICY = ROOT / "specs/round653_gate4_environment_guard_reset_policy.json"


def compile_reset(policy: Path = POLICY, gate3: Path = GATE3) -> dict:
    return compile_environment_contact_guard_reset(gate3, policy)


def contains(interval: list[float], value: float) -> bool:
    return interval[0] <= value <= interval[1]


def exact_event(z_offset: float, normal_velocity_offset: float, gain: float) -> float:
    # gap(t) = 0.001 + z_offset + (-1 + dv)t - gain*t^2
    c = 0.001 + z_offset
    b = -1.0 + normal_velocity_offset
    a = -gain
    discriminant = b * b - 4.0 * a * c
    roots = ((-b + math.sqrt(discriminant)) / (2.0 * a), (-b - math.sqrt(discriminant)) / (2.0 * a))
    return min(root for root in roots if root >= 0.0)


def main() -> int:
    result = compile_reset()
    policy = json.loads(POLICY.read_text())
    event = result["event_time_interval_s"]
    pre = result["pre_reset_state_enclosure"]
    post = result["post_reset_state_enclosure"]
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check(
        "gate3_identity_and_bounded_truth_boundary",
        result["gate_3_evidence_identity"]
        == "d0da3a202aa41b3c683d9b2e95c59194e7bd6dd448e7eaf825bcab2c98e82285"
        and result["single_hybrid_transition_enclosed"]
        and not result["continuous_hybrid_reachability_executed"]
        and not result["continuous_containment_claimed"],
    )
    check(
        "five_dimensional_uncertainty_lineage_preserved",
        result["uncertainty_dimension"] == 5
        and result["named_symbols_preserved"] == sorted(policy["uncertainty_axes"]),
    )
    isolation = result["guard_isolation"]
    check(
        "event_window_brackets_every_trajectory",
        isolation["window_start_gap_interval_m"][0] > 0.0
        and isolation["window_end_gap_interval_m"][1] < 0.0,
    )
    check(
        "event_interval_is_positive_and_within_budget",
        0.0 < event[0] < event[1] < policy["event_window_s"][1]
        and result["event_time_interval_width_s"] < 1e-6,
    )
    check(
        "directed_boundary_signs_certify_isolation",
        isolation["earliest_pre_event_gap_interval_m"][0] > 0.0
        and isolation["earliest_post_boundary_gap_interval_m"][0] <= 0.0
        and isolation["latest_pre_boundary_gap_interval_m"][1] >= 0.0
        and isolation["latest_post_event_gap_interval_m"][1] < 0.0
        and isolation["bisection_iterations_per_boundary"] == 64,
    )
    check(
        "pre_and_post_normal_velocity_signs_are_strict",
        pre["linear_velocity_interval_m_s"][2][1] < 0.0
        and post["linear_velocity_interval_m_s"][2][0] > 0.0
        and result["strictly_incoming_before_reset"]
        and result["strictly_separating_after_reset"],
    )

    rng = random.Random(65304)
    roots_ok = pre_ok = post_ok = impulse_ok = energy_ok = restitution_ok = True
    mass = policy["rigid_body"]["mass_kg"]
    restitution = policy["reset"]["coefficient_of_restitution"]
    for _ in range(4096):
        dx = rng.uniform(-2e-7, 2e-7)
        dy = rng.uniform(-2e-7, 2e-7)
        dz = rng.uniform(-5e-9, 5e-9)
        dv = rng.uniform(-2e-4, 2e-4)
        gain = rng.uniform(0.98, 1.02)
        t = exact_event(dz, dv, gain)
        roots_ok &= contains(event, t)
        p0 = policy["nominal_state"]["center_m"]
        v0 = policy["nominal_state"]["linear_velocity_m_s"]
        offsets = (dx, dy, dz)
        velocity_offsets = (0.0, 0.0, dv)
        force = policy["constant_world_force_n"]
        p = []
        vm = []
        for i in range(3):
            vi = v0[i] + velocity_offsets[i]
            ai = force[i] * gain / mass
            p.append(p0[i] + offsets[i] + vi * t + 0.5 * ai * t * t)
            vm.append(vi + ai * t)
        p[2] = policy["rigid_body"]["radius_m"]
        vp = [vm[0], vm[1], -restitution * vm[2]]
        impulse = -(1.0 + restitution) * mass * vm[2]
        dissipated = 0.5 * mass * (vm[2] ** 2 - vp[2] ** 2)
        pre_ok &= all(contains(pre["center_interval_m"][i], p[i]) for i in range(3))
        pre_ok &= all(contains(pre["linear_velocity_interval_m_s"][i], vm[i]) for i in range(3))
        post_ok &= all(contains(post["center_interval_m"][i], p[i]) for i in range(3))
        post_ok &= all(contains(post["linear_velocity_interval_m_s"][i], vp[i]) for i in range(3))
        impulse_ok &= contains(result["normal_impulse_interval_n_s"], impulse)
        energy_ok &= contains(result["normal_energy_dissipated_interval_j"], dissipated)
        restitution_ok &= math.isclose(vp[2], -restitution * vm[2], rel_tol=0.0, abs_tol=1e-15)
    check("4096_exact_quadratic_event_times_enclosed", roots_ok)
    check("4096_exact_pre_reset_states_enclosed", pre_ok)
    check("4096_exact_post_reset_states_enclosed", post_ok)
    check("4096_exact_normal_impulses_enclosed", impulse_ok)
    check("4096_exact_dissipated_energies_enclosed", energy_ok)
    check("newton_restitution_law_holds_pointwise", restitution_ok)

    check(
        "contact_manifold_and_tangential_continuity_preserved",
        pre["center_interval_m"][2] == [0.1, 0.1]
        and post["center_interval_m"] == pre["center_interval_m"]
        and post["linear_velocity_interval_m_s"][:2] == pre["linear_velocity_interval_m_s"][:2],
    )

    getcontext().prec = 80
    decimal_ok = True
    for dz in (Decimal("-0.000000005"), Decimal("0.000000005")):
        for dv in (Decimal("-0.0002"), Decimal("0.0002")):
            for gain in (Decimal("0.98"), Decimal("1.02")):
                a = -gain
                b = Decimal("-1") + dv
                c = Decimal("0.001") + dz
                discriminant = b * b - Decimal(4) * a * c
                roots = ((-b + discriminant.sqrt()) / (Decimal(2) * a), (-b - discriminant.sqrt()) / (Decimal(2) * a))
                root = min(value for value in roots if value >= 0)
                decimal_ok &= contains(event, float(root))
    check("high_precision_corner_root_oracle_enclosed", decimal_ok)
    check(
        "deterministic_guard_reset_receipt",
        compile_reset()["environment_contact_guard_reset_receipt_id"]
        == result["environment_contact_guard_reset_receipt_id"],
    )

    with tempfile.TemporaryDirectory(prefix="wm653-g4-") as temp:
        td = Path(temp)
        output = td / "nested" / "certificate.json"
        run = subprocess.run(
            [sys.executable, str(ROOT / "build_environment_contact_guard_reset.py"), "--gate3", str(GATE3), "--policy", str(POLICY), "--output", str(output)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        cli = json.loads(output.read_text()) if output.is_file() else {}
        attacks = []
        mutations = (
            lambda z: z.__setitem__("event_window_s", [0.0, 0.0005]),
            lambda z: z.__setitem__("maximum_bisection_iterations", 4),
            lambda z: z["rigid_body"].__setitem__("mass_kg", 1.0),
            lambda z: z["reset"].__setitem__("coefficient_of_restitution", 1.2),
            lambda z: z["uncertainty_axes"].__setitem__("actuator_gain", [0.5, 1.5]),
            lambda z: z["modalities"].__setitem__("image_input", True),
            lambda z: z["authority"].__setitem__("physical_execution_authorized", True),
        )
        for index, mutation in enumerate(mutations):
            attacked = copy.deepcopy(policy)
            mutation(attacked)
            path = td / f"policy-attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                compile_reset(path)
                attacks.append(False)
            except (EnvironmentContactGuardResetError, ValueError, OSError):
                attacks.append(True)
        bad_gate3 = json.loads(GATE3.read_text())
        bad_gate3["evidence_identity"] = "0" * 64
        bad_gate3_path = td / "bad-gate3.json"
        bad_gate3_path.write_bytes(canonical(bad_gate3))
        try:
            compile_reset(POLICY, bad_gate3_path)
            attacks.append(False)
        except (EnvironmentContactGuardResetError, ValueError, OSError):
            attacks.append(True)
        check(
            "cli_policy_lineage_modality_authority_and_claim_controls",
            run.returncode == 0
            and cli.get("environment_contact_guard_reset_receipt_id")
            == result["environment_contact_guard_reset_receipt_id"]
            and all(attacks)
            and not any(
                result[key]
                for key in (
                    "continuous_hybrid_reachability_executed",
                    "continuous_containment_claimed",
                    "visual_processing_performed",
                    "training_executed",
                    "hardware_dispatch_performed",
                    "safety_approval_received",
                    "deployment_approved",
                    "physical_execution_authorized",
                )
            ),
        )

    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round653.environment-contact-guard-reset-evidence.v1",
        "round": 653,
        "gate": 4,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_3_evidence_identity": result["gate_3_evidence_identity"],
        "environment_contact_guard_reset_receipt_id": result["environment_contact_guard_reset_receipt_id"],
        "uncertainty_dimension": result["uncertainty_dimension"],
        "deterministic_continuum_sample_count": 4096,
        "event_time_interval_s": event,
        "event_time_interval_width_s": result["event_time_interval_width_s"],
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
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-653-environment-contact-guard-reset-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
