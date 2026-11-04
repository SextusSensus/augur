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

from src.nonlocal_tetrahedral_chain_contract import canonical
from src.smooth_separated_taylor_flow import (
    SmoothSeparatedTaylorFlowError,
    compile_smooth_separated_taylor_flow,
)
from src.validated_interval_dependency_kernel import AffineForm

GATE2 = ROOT / "data/round-653-validated-interval-dependency-kernel-evidence.json"
POLICY = ROOT / "specs/round653_gate3_smooth_separated_taylor_flow_policy.json"


def compile_flow(policy: Path = POLICY, gate2: Path = GATE2) -> dict:
    return compile_smooth_separated_taylor_flow(gate2, policy)


def contains(interval: list[float], value: float) -> bool:
    return interval[0] <= value <= interval[1]


def main() -> int:
    result = compile_flow()
    policy = json.loads(POLICY.read_text())
    state = result["state_enclosure"]
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check(
        "gate2_identity_and_bounded_truth_boundary",
        result["gate_2_evidence_identity"]
        == "cb4fdbb5847339e3c73a30f5086ede01f96b2436b4f3e82006c0edb0b859c13d"
        and result["continuous_box_flow_enclosed"]
        and not result["continuous_hybrid_reachability_executed"]
        and not result["continuous_containment_claimed"],
    )
    check(
        "five_dimensional_named_uncertainty_preserved",
        result["uncertainty_dimension"] == 5
        and result["named_symbols_preserved"] == sorted(policy["uncertainty_axes"]),
    )
    check(
        "exact_second_order_flow_contract",
        result["flow_polynomial_order"] == 2
        and result["analytical_truncation_remainder_zero"]
        and result["step_duration_s"] == policy["step_duration_s"],
    )

    h = policy["step_duration_s"]
    mass = policy["rigid_body"]["mass_kg"]
    force = policy["constant_world_force_n"]
    p0 = policy["nominal_state"]["center_m"]
    v0 = policy["nominal_state"]["linear_velocity_m_s"]
    nominal_p = [p0[i] + h * v0[i] + 0.5 * h * h * force[i] / mass for i in range(3)]
    nominal_v = [v0[i] + h * force[i] / mass for i in range(3)]
    check(
        "nominal_analytic_state_is_enclosed",
        all(contains(state["center_interval_m"][i], nominal_p[i]) for i in range(3))
        and all(contains(state["linear_velocity_interval_m_s"][i], nominal_v[i]) for i in range(3)),
    )
    check(
        "position_intervals_are_nonempty_and_outward",
        all(x[0] < x[1] for x in state["center_interval_m"])
        and all(x[0] < nominal_p[i] < x[1] for i, x in enumerate(state["center_interval_m"])),
    )
    check(
        "velocity_intervals_are_nonempty_and_outward",
        all(x[0] < x[1] for x in state["linear_velocity_interval_m_s"])
        and all(x[0] < nominal_v[i] < x[1] for i, x in enumerate(state["linear_velocity_interval_m_s"])),
    )
    check(
        "both_analytic_guards_are_strictly_separated",
        result["every_guard_strictly_separated"]
        and len(result["separation_guard_certificates"]) == 2
        and all(
            g["strictly_separated"]
            and g["gap_interval_m"][0] > g["minimum_required_gap_m"]
            for g in result["separation_guard_certificates"]
        ),
    )
    check(
        "guard_enclosures_preserve_state_dependencies",
        set(result["separation_guard_certificates"][0]["gap_affine_coefficients"])
        == {
            "actuator_gain",
            "rigid_center_z_offset_m",
            "rigid_normal_velocity_offset_m_s",
        }
        and set(result["separation_guard_certificates"][1]["gap_affine_coefficients"])
        == set(policy["uncertainty_axes"]),
    )
    check(
        "roundoff_remainders_are_explicit",
        all(r[0] < 0 < r[1] for r in state["center_remainder_interval_m"])
        and all(r[0] < 0 < r[1] for r in state["linear_velocity_remainder_interval_m_s"])
        and all(
            g["gap_remainder_interval_m"][0] < 0 < g["gap_remainder_interval_m"][1]
            for g in result["separation_guard_certificates"]
        ),
    )
    pc = state["center_affine_coefficients"]
    vc = state["linear_velocity_affine_coefficients"]
    check(
        "physical_dependency_coefficients_match_exact_flow",
        math.isclose(pc[0]["rigid_center_x_offset_m"], 2e-7, rel_tol=0, abs_tol=1e-22)
        and math.isclose(pc[0]["actuator_gain"], 0.5 * h * h * force[0] / mass * 0.02, rel_tol=1e-15)
        and math.isclose(pc[2]["rigid_normal_velocity_offset_m_s"], -h * 2e-4, rel_tol=1e-15)
        and math.isclose(vc[0]["actuator_gain"], h * force[0] / mass * 0.02, rel_tol=1e-15)
        and math.isclose(vc[2]["rigid_normal_velocity_offset_m_s"], -2e-4, rel_tol=1e-15),
    )

    rng = random.Random(65303)
    sampled = True
    for _ in range(4096):
        eps = {name: rng.uniform(-1.0, 1.0) for name in policy["uncertainty_axes"]}
        offsets = [
            2e-7 * eps["rigid_center_x_offset_m"],
            2e-7 * eps["rigid_center_y_offset_m"],
            5e-9 * eps["rigid_center_z_offset_m"],
        ]
        dvn = 2e-4 * eps["rigid_normal_velocity_offset_m_s"]
        gain = 1.0 + 0.02 * eps["actuator_gain"]
        p = []
        v = []
        for i in range(3):
            vi = v0[i] + policy["normal_velocity_direction"][i] * dvn
            ai = force[i] * gain / mass
            p.append(p0[i] + offsets[i] + h * vi + 0.5 * h * h * ai)
            v.append(vi + h * ai)
        if not all(contains(state["center_interval_m"][i], p[i]) for i in range(3)):
            sampled = False
            break
        if not all(contains(state["linear_velocity_interval_m_s"][i], v[i]) for i in range(3)):
            sampled = False
            break
        for guard, certificate in zip(policy["separation_guards"], result["separation_guard_certificates"]):
            gap = sum(n * x for n, x in zip(guard["unit_normal"], p)) - guard["plane_offset_m"] - policy["rigid_body"]["radius_m"]
            if not contains(certificate["gap_interval_m"], gap):
                sampled = False
                break
    check("4096_deterministic_interior_continuum_samples_enclosed", sampled)

    getcontext().prec = 80
    dh = Decimal(str(h))
    decimal_ok = True
    for i in range(3):
        dp = Decimal(str(p0[i])) + dh * Decimal(str(v0[i])) + Decimal("0.5") * dh * dh * Decimal(str(force[i])) / Decimal(str(mass))
        dv = Decimal(str(v0[i])) + dh * Decimal(str(force[i])) / Decimal(str(mass))
        decimal_ok &= contains(state["center_interval_m"][i], float(dp))
        decimal_ok &= contains(state["linear_velocity_interval_m_s"][i], float(dv))
    check("high_precision_decimal_flow_oracle_enclosed", decimal_ok)

    parent = AffineForm.symbol("actuator_gain", 0.98, 1.02)
    left, right = parent.split_symbol("actuator_gain")
    parent_i = parent.interval()
    child_hull = left.interval().hull(right.interval())
    check(
        "subdivision_children_cover_parent_control_axis",
        child_hull.lower <= parent_i.lower
        and child_hull.upper >= parent_i.upper
        and abs(dict(left.coefficients)["actuator_gain"]) < abs(dict(parent.coefficients)["actuator_gain"]),
    )

    gain_endpoints_ok = True
    for gain in (0.98, 1.02):
        for i in range(3):
            pv = p0[i] + h * v0[i] + 0.5 * h * h * force[i] * gain / mass
            vv = v0[i] + h * force[i] * gain / mass
            gain_endpoints_ok &= contains(state["center_interval_m"][i], pv)
            gain_endpoints_ok &= contains(state["linear_velocity_interval_m_s"][i], vv)
    check("actuator_gain_endpoint_extrema_enclosed", gain_endpoints_ok)
    check(
        "deterministic_smooth_flow_receipt",
        compile_flow()["smooth_separated_taylor_flow_receipt_id"]
        == result["smooth_separated_taylor_flow_receipt_id"],
    )

    with tempfile.TemporaryDirectory(prefix="wm653-g3-") as temp:
        td = Path(temp)
        output = td / "nested" / "certificate.json"
        run = subprocess.run(
            [
                sys.executable,
                str(ROOT / "build_smooth_separated_taylor_flow.py"),
                "--gate2",
                str(GATE2),
                "--policy",
                str(POLICY),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        cli = json.loads(output.read_text()) if output.is_file() else {}
        attacks = []
        mutations = (
            lambda z: z.__setitem__("step_duration_s", 0.002),
            lambda z: z["rigid_body"].__setitem__("mass_kg", 1.0),
            lambda z: z["uncertainty_axes"].__setitem__("actuator_gain", [0.0, 2.0]),
            lambda z: z["separation_guards"][0].__setitem__("minimum_gap_m", -1.0),
            lambda z: z["modalities"].__setitem__("video_input", True),
            lambda z: z["authority"].__setitem__("physical_execution_authorized", True),
        )
        for index, mutation in enumerate(mutations):
            attacked = copy.deepcopy(policy)
            mutation(attacked)
            path = td / f"policy-attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                compile_flow(path)
                attacks.append(False)
            except (SmoothSeparatedTaylorFlowError, ValueError, OSError):
                attacks.append(True)
        bad_gate2 = json.loads(GATE2.read_text())
        bad_gate2["evidence_identity"] = "0" * 64
        bad_gate2_path = td / "bad-gate2.json"
        bad_gate2_path.write_bytes(canonical(bad_gate2))
        try:
            compile_flow(POLICY, bad_gate2_path)
            attacks.append(False)
        except (SmoothSeparatedTaylorFlowError, ValueError, OSError):
            attacks.append(True)
        check(
            "cli_policy_lineage_modality_authority_and_truth_controls",
            run.returncode == 0
            and cli.get("smooth_separated_taylor_flow_receipt_id")
            == result["smooth_separated_taylor_flow_receipt_id"]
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
        "schema": "worldmodel.round653.smooth-separated-taylor-flow-evidence.v1",
        "round": 653,
        "gate": 3,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_2_evidence_identity": result["gate_2_evidence_identity"],
        "smooth_separated_taylor_flow_receipt_id": result["smooth_separated_taylor_flow_receipt_id"],
        "uncertainty_dimension": result["uncertainty_dimension"],
        "deterministic_continuum_sample_count": 4096,
        "flow_polynomial_order": result["flow_polynomial_order"],
        "analytical_truncation_remainder_zero": result["analytical_truncation_remainder_zero"],
        "strict_separation_guard_count": len(result["separation_guard_certificates"]),
        "continuous_box_flow_enclosed": True,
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
    (ROOT / "data/round-653-smooth-separated-taylor-flow-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
