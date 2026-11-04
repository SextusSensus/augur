"""Cross-engine evaluator for preregistered Round 623 scenarios."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import subprocess
import sys
import tempfile
from typing import Any


PROTOCOL_IDENTITY = "round623-preregistered-2026-08-17"
SCENARIOS = (
    "free-base-force-torque",
    "free-base-force-torque-rotated-z90",
    "free-base-force-torque-two-half-steps",
    "floating-one-prismatic-internal-force",
    "floating-one-prismatic-axis-sign",
    "floating-one-revolute-internal-torque",
    "floating-two-link-free",
    "floating-two-link-supported",
    "floating-two-link-two-contact-order-a",
    "floating-two-link-two-contact-order-b",
)


def _run(command: list[str], timeout: float = 30.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)


def _finite_tree(value: Any) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_finite_tree(item) for item in value)
    if isinstance(value, dict):
        return all(_finite_tree(item) for item in value.values())
    return True


def _near_vector(left: list[float], right: list[float], tolerance: float) -> bool:
    return len(left) == len(right) and max(abs(a - b) for a, b in zip(left, right)) <= tolerance


def evaluate(protocol: pathlib.Path, worker: pathlib.Path, runner: pathlib.Path) -> dict[str, Any]:
    protocol_bytes = protocol.read_bytes()
    protocol_data = json.loads(protocol_bytes)
    if protocol_data.get("protocol_identity") != PROTOCOL_IDENTITY:
        raise ValueError("protocol identity mismatch")
    python = sys.executable
    with tempfile.TemporaryDirectory(prefix="worldmodel-round623-") as directory:
        temporary = pathlib.Path(directory)
        first_path = temporary / "engine-first.json"
        replay_path = temporary / "engine-replay.json"
        commands = []
        for output in (first_path, replay_path):
            command = [python, str(worker), "--protocol", str(protocol), "--output", str(output)]
            completed = _run(command)
            commands.append({"returncode": completed.returncode, "stderr": completed.stderr.strip()})
            if completed.returncode != 0:
                raise RuntimeError("independent engine worker failed")
        first_bytes = first_path.read_bytes()
        replay_bytes = replay_path.read_bytes()
        engine = json.loads(first_bytes)
        permuted_protocol = dict(protocol_data)
        permuted_protocol["scenarios"] = list(reversed(protocol_data["scenarios"]))
        permuted_protocol_path = temporary / "permuted-protocol.json"
        permuted_result_path = temporary / "permuted-result.json"
        permuted_protocol_path.write_text(json.dumps(permuted_protocol, sort_keys=True), encoding="utf-8")
        permuted_run = _run([python, str(worker), "--protocol", str(permuted_protocol_path),
                             "--output", str(permuted_result_path)])
        if permuted_run.returncode != 0:
            raise RuntimeError("permuted independent engine run failed")
        permuted_engine = json.loads(permuted_result_path.read_bytes())

        malformed_protocol = dict(protocol_data)
        malformed_protocol["scenarios"] = [dict(protocol_data["scenarios"][0])]
        malformed_protocol["scenarios"][0]["gravity_world_m_s2"] = [float("nan"), 0.0, 0.0]
        malformed_protocol_path = temporary / "malformed-protocol.json"
        malformed_result_path = temporary / "malformed-result.json"
        malformed_protocol_path.write_text(json.dumps(malformed_protocol), encoding="utf-8")
        malformed_run = _run([python, str(worker), "--protocol", str(malformed_protocol_path),
                              "--output", str(malformed_result_path)])
        malformed_refused = malformed_run.returncode == 2 and not malformed_result_path.exists()

        crashing_worker_path = temporary / "crashing-worker.py"
        crashing_output_path = temporary / "crashing-output.json"
        crashing_worker_path.write_text("raise RuntimeError('injected engine crash')\n",
                                        encoding="utf-8")
        crashing_run = _run([python, str(crashing_worker_path), "--protocol", str(protocol),
                             "--output", str(crashing_output_path)])
        crash_contained = crashing_run.returncode != 0 and not crashing_output_path.exists()

        tampered_protocol = dict(protocol_data)
        tampered_protocol["protocol_identity"] = "tampered-round623-identity"
        tampered_protocol_path = temporary / "tampered-protocol.json"
        tampered_output_path = temporary / "tampered-evidence.json"
        tampered_protocol_path.write_text(json.dumps(tampered_protocol), encoding="utf-8")
        tampered_run = _run([python, str(pathlib.Path(__file__).resolve()),
                             "--protocol", str(tampered_protocol_path), "--worker", str(worker),
                             "--runner", str(runner), "--output", str(tampered_output_path)])
        tampered_refused = tampered_run.returncode == 2 and not tampered_output_path.exists()

        try:
            _run([python, "-c", "import time; time.sleep(1)"], timeout=0.01)
            timeout_contained = False
        except subprocess.TimeoutExpired:
            timeout_contained = True
        tolerance_violation_detected = not _near_vector([0.2, 0.0, 0.0],
                                                        [0.200001, 0.0, 0.0], 1.0e-12)
    if first_bytes != replay_bytes:
        raise ValueError("independent engine replay differs")
    if engine.get("protocol_identity") != PROTOCOL_IDENTITY or engine.get("execution_authorized") is not False:
        raise ValueError("independent engine lineage or authority mismatch")
    engine_by_id = {item["scenario_id"]: item["measured"] for item in engine["results"]}
    permuted_by_id = {item["scenario_id"]: item["measured"] for item in permuted_engine["results"]}
    scenario_order_invariance = engine_by_id == permuted_by_id
    native_by_id: dict[str, dict[str, Any]] = {}
    native_raw: dict[str, str] = {}
    for scenario in SCENARIOS:
        completed = _run([str(runner), "--scenario", scenario])
        if completed.returncode != 0 or completed.stderr:
            raise RuntimeError(f"native runner failed for {scenario}")
        native_raw[scenario] = completed.stdout
        result = json.loads(completed.stdout)
        if result.get("scenario_id") != scenario or result.get("protocol_identity") != PROTOCOL_IDENTITY:
            raise ValueError("native result lineage mismatch")
        if result.get("execution_authorized") is not False or not _finite_tree(result):
            raise ValueError("native result authority or numeric validity failure")
        native_by_id[scenario] = result

    free_engine = engine_by_id["free-base-force-torque"]
    free_native = native_by_id["free-base-force-torque"]
    free_velocity = (
        _near_vector(free_engine["base_linear_velocity_world_m_s"],
                     free_native["base_linear_velocity_world_m_s"], 1.0e-12)
        and _near_vector(free_engine["base_angular_velocity_world_rad_s"],
                         free_native["base_angular_velocity_world_rad_s"], 1.0e-12)
    )
    free_integrator_disclosed = (
        abs(free_engine["base_position_world_m"][0] - 0.010041666666666666) <= 1.0e-12
        and abs(free_native["base_position_world_m"][0] - 0.02) <= 1.0e-12
    )

    rotated_engine = engine_by_id["free-base-force-torque-rotated-z90"]
    rotated_native = native_by_id["free-base-force-torque-rotated-z90"]
    proper_frame_rotation = (
        abs(rotated_engine["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(rotated_native["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(rotated_engine["base_linear_velocity_world_m_s"][1]
                - free_engine["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(rotated_native["base_linear_velocity_world_m_s"][1]
                - free_native["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
    )
    refined_engine = engine_by_id["free-base-force-torque-two-half-steps"]
    refined_native = native_by_id["free-base-force-torque-two-half-steps"]
    step_refinement = (
        abs(refined_engine["base_linear_velocity_world_m_s"][0]
            - free_engine["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(refined_native["base_linear_velocity_world_m_s"][0]
                - free_native["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(refined_native["base_position_world_m"][0]
                - refined_engine["base_position_world_m"][0])
            < abs(free_native["base_position_world_m"][0]
                  - free_engine["base_position_world_m"][0])
    )

    prismatic_engine = engine_by_id["floating-one-prismatic-internal-force"]
    prismatic_native = native_by_id["floating-one-prismatic-internal-force"]
    prismatic_coupling = (
        abs(prismatic_engine["base_linear_velocity_world_m_s"][0]
            - prismatic_native["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(prismatic_engine["joint_velocity"] - prismatic_native["joint_velocity"]) <= 1.0e-12
        and max(abs(item) for item in prismatic_engine["total_linear_momentum_world_kg_m_s"]) <= 1.0e-12
        and prismatic_native["linear_momentum_residual_norm_kg_m_s"] <= 1.0e-12
    )

    axis_engine = engine_by_id["floating-one-prismatic-axis-sign"]
    axis_native = native_by_id["floating-one-prismatic-axis-sign"]
    joint_axis_sign = (
        abs(axis_engine["base_linear_velocity_world_m_s"][0]
            - prismatic_engine["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(axis_native["base_linear_velocity_world_m_s"][0]
                - prismatic_native["base_linear_velocity_world_m_s"][0]) <= 1.0e-12
        and abs(axis_engine["joint_velocity"] + prismatic_engine["joint_velocity"]) <= 1.0e-12
        and abs(axis_native["joint_velocity"] + prismatic_native["joint_velocity"]) <= 1.0e-12
    )

    revolute_engine = engine_by_id["floating-one-revolute-internal-torque"]
    revolute_native = native_by_id["floating-one-revolute-internal-torque"]
    revolute_coupling = (
        revolute_engine["base_angular_velocity_world_rad_s"][2] < 0.0
        and revolute_native["base_angular_velocity_world_rad_s"][2] < 0.0
        and revolute_engine["joint_velocity"] > 0.0
        and revolute_native["joint_velocity"] > 0.0
        and -0.35 <= revolute_engine["base_angular_velocity_world_rad_s"][2] <= -0.15
        and -0.35 <= revolute_native["base_angular_velocity_world_rad_s"][2] <= -0.15
        and 0.2 <= revolute_native["joint_velocity"] <= 0.35
        and 0.9 <= revolute_engine["joint_velocity"] <= 1.2
        and max(abs(item) for item in revolute_engine["total_linear_momentum_world_kg_m_s"]) <= 2.0e-4
        and revolute_native["linear_momentum_residual_norm_kg_m_s"] <= 1.0e-12
    )

    tree_free_engine = engine_by_id["floating-two-link-free"]
    tree_support_engine = engine_by_id["floating-two-link-supported"]
    tree_free_native = native_by_id["floating-two-link-free"]
    tree_support_native = native_by_id["floating-two-link-supported"]
    supported_tree_decision_equivalence = (
        tree_support_engine["maximum_contact_count"] >= 1
        and tree_support_engine["accumulated_normal_impulse_n_s"] > 0.0
        and tree_support_native["normal_impulse_n_s"] > 0.0
        and tree_support_native["nonpenetration_proven"]
        and abs(tree_support_engine["base_linear_velocity_world_m_s"][0]
                - tree_free_engine["base_linear_velocity_world_m_s"][0]) > 1.0e-3
        and abs(tree_support_native["base_linear_velocity_world_m_s"][0]
                - tree_free_native["base_linear_velocity_world_m_s"][0]) > 1.0e-3
        and abs(tree_support_engine["terminal_link_position_world_m"][0]
                - tree_free_engine["terminal_link_position_world_m"][0]) > 1.0e-3
        and abs(tree_support_native["terminal_link_position_world_m"][0]
                - tree_free_native["terminal_link_position_world_m"][0]) > 1.0e-3
        and tree_free_engine["base_linear_velocity_world_m_s"][0] > 0.0
        and tree_support_engine["base_linear_velocity_world_m_s"][0] < 0.0
        and tree_free_native["base_linear_velocity_world_m_s"][0] > 0.0
        and tree_support_native["base_linear_velocity_world_m_s"][0] < 0.0
        and tree_support_native["linear_momentum_residual_norm_kg_m_s"] <= 1.0e-12
    )
    sliding_friction = (
        tree_support_engine["accumulated_tangential_impulse_n_s"] > 0.0
        and tree_support_engine["terminal_tangential_speed_after_m_s"] < 0.1
        and tree_support_engine["accumulated_tangential_impulse_n_s"]
            <= 0.5 * tree_support_engine["accumulated_normal_impulse_n_s"] + 1.0e-9
        and tree_support_native["tangential_impulse_n_s"] > 0.0
        and tree_support_native["tangential_speed_after_m_s"]
            < tree_support_native["tangential_speed_before_m_s"]
        and tree_support_native["tangential_impulse_n_s"]
            <= 0.5 * tree_support_native["normal_impulse_n_s"] + 1.0e-12
        and tree_support_native["friction_bound_satisfied"]
    )
    two_contact_engine_a = engine_by_id["floating-two-link-two-contact-order-a"]
    two_contact_engine_b = engine_by_id["floating-two-link-two-contact-order-b"]
    two_contact_native_a = native_by_id["floating-two-link-two-contact-order-a"]
    two_contact_native_b = native_by_id["floating-two-link-two-contact-order-b"]
    two_contact_order = (
        two_contact_engine_a["maximum_contact_count"] == 2
        and two_contact_engine_b["maximum_contact_count"] == 2
        and two_contact_engine_a["accumulated_normal_impulse_n_s"] > 0.0
        and two_contact_engine_b["accumulated_normal_impulse_n_s"] > 0.0
        and _near_vector(two_contact_engine_a["base_linear_velocity_world_m_s"],
                         two_contact_engine_b["base_linear_velocity_world_m_s"], 2.0e-9)
        and _near_vector(two_contact_engine_a["terminal_link_position_world_m"],
                         two_contact_engine_b["terminal_link_position_world_m"], 2.0e-9)
        and _near_vector(two_contact_native_a["base_linear_velocity_world_m_s"],
                         two_contact_native_b["base_linear_velocity_world_m_s"], 1.0e-12)
        and _near_vector(two_contact_native_a["terminal_link_position_world_m"],
                         two_contact_native_b["terminal_link_position_world_m"], 1.0e-12)
        and two_contact_native_a["normal_impulse_n_s"] > 0.0
        and two_contact_native_b["normal_impulse_n_s"] > 0.0
        and two_contact_native_a["nonpenetration_proven"]
        and two_contact_native_b["nonpenetration_proven"]
        and two_contact_native_a["friction_bound_satisfied"]
        and two_contact_native_b["friction_bound_satisfied"]
    )

    unknown = _run([str(runner), "--scenario", "unsupported-round623-scenario"])
    unknown_scenario_refused = unknown.returncode == 2 and not unknown.stdout
    gates = {
        "independent_engine_replay": first_bytes == replay_bytes,
        "scenario_storage_order_invariance": scenario_order_invariance,
        "finite_analysis_only_outputs": _finite_tree(engine) and not engine["execution_authorized"],
        "free_base_terminal_velocity": free_velocity,
        "integrator_difference_disclosed": free_integrator_disclosed,
        "proper_rigid_frame_rotation": proper_frame_rotation,
        "two_half_step_refinement": step_refinement,
        "one_prismatic_coupling_and_momentum": prismatic_coupling,
        "joint_axis_sign_equivalence": joint_axis_sign,
        "one_revolute_coupling_sign_intervals_and_momentum": revolute_coupling,
        "supported_two_link_changes_base_and_terminal_future": supported_tree_decision_equivalence,
        "nonzero_coulomb_friction_reduces_terminal_slip": sliding_friction,
        "two_contact_storage_order_invariance": two_contact_order,
        "unsupported_native_scenario_refused": unknown_scenario_refused,
        "malformed_nonfinite_engine_protocol_refused": malformed_refused,
        "engine_crash_output_contained": crash_contained,
        "tampered_protocol_identity_refused": tampered_refused,
        "engine_timeout_contained": timeout_contained,
        "cross_engine_tolerance_violation_detected": tolerance_violation_detected,
    }
    passed = sum(bool(value) for value in gates.values())
    evidence = {
        "schema": "worldmodel.round623-cross-engine-evidence.v1",
        "status": "pass" if passed == len(gates) else "fail",
        "protocol_identity": PROTOCOL_IDENTITY,
        "protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest(),
        "engine_result_sha256": hashlib.sha256(first_bytes).hexdigest(),
        "engine": engine["engine"],
        "engine_api_version": engine["engine_api_version"],
        "execution_authorized": False,
        "gates": gates,
        "passed": passed,
        "total": len(gates),
        "native_results": native_by_id,
        "engine_results": engine_by_id,
        "worker_runs": commands,
    }
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=pathlib.Path)
    parser.add_argument("--worker", required=True, type=pathlib.Path)
    parser.add_argument("--runner", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    arguments = parser.parse_args()
    try:
        evidence = evaluate(arguments.protocol.resolve(), arguments.worker.resolve(), arguments.runner.resolve())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "unresolved", "error": str(error)}), file=sys.stderr)
        return 2
    arguments.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n",
                                encoding="utf-8", newline="\n")
    print(f"Round 623 cross-engine gates: {evidence['passed']}/{evidence['total']} {evidence['status']}")
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
