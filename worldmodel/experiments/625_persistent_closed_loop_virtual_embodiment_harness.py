#!/usr/bin/env python3
"""Focused adversarial and covariance evidence for Round 625."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


controller = load("round625_controller", ROOT / "runtime" / "round625_closed_loop_virtual_controller.py")
round624 = load("round624_harness_for_round625", ROOT / "experiments" / "624_independent_runtime_safety_shadow_deployment_harness.py")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def command_json(command: list[str]) -> dict[str, Any]:
    completed = subprocess.run(command, capture_output=True, timeout=10.0, check=False)
    require(completed.returncode == 0 and not completed.stderr, f"native command failed: {completed.stderr[:512]!r}")
    value = json.loads(completed.stdout)
    require(isinstance(value, dict) and value.get("execution_authorized") is False, "native output authority/schema failure")
    return value


def plan(runner: Path, sequence: int, state: list[float], goal: float, horizon: int = 18) -> dict[str, Any]:
    values: list[float | int] = [sequence, 0.02, *state, goal, horizon, 64]
    command = [str(runner), "--plan"] + [str(int(value)) if index == 0 else format(float(value), ".17g") for index, value in enumerate(values)]
    return command_json(command)


def rollout(runner: Path, sequence: int, duration: float, state: list[float], effort: float) -> dict[str, Any]:
    values: list[float | int] = [sequence, duration, *state, effort]
    command = [str(runner), "--rollout"] + [str(int(value)) if index == 0 else format(float(value), ".17g") for index, value in enumerate(values)]
    return command_json(command)


class PlantClient:
    def __init__(self, plant: Path, protocol: Path, identity: str) -> None:
        self.process = subprocess.Popen(
            [sys.executable, str(plant), "--protocol", str(protocol)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0,
        )
        ready = self.request({"op": "initialize", "protocol_identity": identity, "session_id": "round625-adversarial", "contact": False})
        require(ready.get("status") == "ready", "plant did not initialize")

    def request(self, value: Mapping[str, Any]) -> dict[str, Any]:
        require(self.process.stdin is not None and self.process.stdout is not None, "plant pipes unavailable")
        self.process.stdin.write(json.dumps(value, separators=(",", ":"), allow_nan=True).encode() + b"\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        require(bool(line), "plant exited without response")
        response = json.loads(line)
        require(isinstance(response, dict), "plant response schema")
        return response

    def close(self) -> None:
        if self.process.poll() is None:
            require(self.request({"op": "shutdown"}).get("status") == "closed", "plant shutdown refused")
        if self.process.stdin:
            self.process.stdin.close()
        self.process.wait(timeout=3)
        require(self.process.returncode == 0, "plant process failed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=ROOT / "specs" / "round625_persistent_closed_loop_virtual_embodiment.json")
    parser.add_argument("--gateway-config", type=Path, default=ROOT / "configs" / "round624_runtime_safety_shadow_deployment.json")
    parser.add_argument("--gateway", type=Path, default=ROOT / "runtime" / "round624_independent_safety_gateway.py")
    parser.add_argument("--runner", type=Path, default=ROOT / "build-round625" / "Release" / "worldmodel_round625_abi269_state_rollout_runner.exe")
    parser.add_argument("--plant", type=Path, default=ROOT / "simulators" / "round625_stateful_pybullet_plant.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    gateway_config = json.loads(args.gateway_config.read_text(encoding="utf-8"))
    gateway_config["_path"] = str(args.gateway_config.resolve())
    results: dict[str, Any] = {}

    # Candidate enumeration order is non-semantic: the native causal plan and the
    # independently measured terminal state must remain identical.
    forward = controller.run_episode(
        protocol, gateway_config, args.gateway.resolve(), args.runner.resolve(),
        args.plant.resolve(), args.protocol.resolve(), candidate_order=[-1.0, 0.0, 1.0], session_suffix="order-forward",
        contact=False,
    )
    reverse = controller.run_episode(
        protocol, gateway_config, args.gateway.resolve(), args.runner.resolve(),
        args.plant.resolve(), args.protocol.resolve(), candidate_order=[1.0, 0.0, -1.0], session_suffix="order-reverse",
        contact=False,
    )
    forward_actions = [item["selected_effort_n"] for item in forward["traces"]]
    reverse_actions = [item["selected_effort_n"] for item in reverse["traces"]]
    require(forward_actions == reverse_actions, "candidate order changed action sequence")
    require(forward["final_state_identity"] == reverse["final_state_identity"], "candidate order changed measured terminal state")
    results["candidate_order_invariance"] = {
        "cycles": len(forward_actions), "identical_actions": True,
        "identical_terminal_state": True, "final_state_identity": forward["final_state_identity"],
    }

    zero_state = [0.0] * 11
    positive = plan(args.runner.resolve(), 0, zero_state, 0.05)
    negative = plan(args.runner.resolve(), 0, zero_state, -0.05)
    require(positive["selected_effort_n"] == -negative["selected_effort_n"] != 0.0, "joint-axis sign covariance failed")
    require(positive["action_sequence_n"] == [-item for item in negative["action_sequence_n"]], "planned sequence sign covariance failed")
    shifted = plan(args.runner.resolve(), 100, zero_state, 0.05)
    require(positive["selected_effort_n"] == shifted["selected_effort_n"], "time-origin shift changed decision")
    require(positive["action_sequence_n"] == shifted["action_sequence_n"], "time-origin shift changed action program")
    x_velocity = [0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    y_velocity = [0.0, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    rotated_x = plan(args.runner.resolve(), 0, x_velocity, 0.05)
    rotated_y = plan(args.runner.resolve(), 0, y_velocity, 0.05)
    require(rotated_x["selected_effort_n"] == rotated_y["selected_effort_n"], "proper frame rotation changed scalar joint action")
    results["covariance"] = {
        "joint_axis_action_sign": True, "time_origin_shift": True,
        "proper_base_velocity_rotation": True,
    }

    # Half-step refinement: compare full step to compositions at dt/2 and dt/4.
    full = rollout(args.runner.resolve(), 0, 0.02, zero_state, 1.0)
    half_1 = rollout(args.runner.resolve(), 0, 0.01, zero_state, 1.0)
    half_state = [*half_1["base_position_world_m"], *half_1["base_linear_velocity_world_m_s"],
                  *half_1["base_angular_velocity_world_rad_s"], half_1["joint_position_m"], half_1["joint_velocity_m_s"]]
    half_2 = rollout(args.runner.resolve(), 1, 0.01, half_state, 1.0)
    quarter = None
    quarter_state = zero_state
    for index in range(4):
        quarter = rollout(args.runner.resolve(), index, 0.005, quarter_state, 1.0)
        quarter_state = [*quarter["base_position_world_m"], *quarter["base_linear_velocity_world_m_s"],
                         *quarter["base_angular_velocity_world_rad_s"], quarter["joint_position_m"], quarter["joint_velocity_m_s"]]
    require(quarter is not None, "quarter refinement missing")
    half_difference = abs(full["joint_position_m"] - half_2["joint_position_m"])
    quarter_difference = abs(half_2["joint_position_m"] - quarter["joint_position_m"])
    require(quarter_difference < half_difference and math.isclose(quarter_difference / half_difference, 0.5, rel_tol=1e-9), "refinement did not show first-order convergence")
    results["half_step_refinement"] = {
        "full_vs_half_joint_position_abs_m": half_difference,
        "half_vs_quarter_joint_position_abs_m": quarter_difference,
        "observed_error_ratio": quarter_difference / half_difference,
        "reported_order": 1,
    }

    # The stateful plant must reject bad lineage/nonfinite action without advancing.
    plant = PlantClient(args.plant.resolve(), args.protocol.resolve(), protocol["protocol_identity"])
    try:
        initial = plant.request({"op": "state"})["state"]
        bad_requests = {
            "stale_state": {
                "op": "step", "protocol_identity": protocol["protocol_identity"], "session_id": "round625-adversarial",
                "sequence": 0, "decision_id": "tampered", "effort_n": 1.0, "duration_s": 0.02,
                "prior_state_identity": "0" * 64, "virtual_dispatch_authorized": True,
                "physical_execution_authorized": False,
            },
            "nonfinite_action": {
                "op": "step", "protocol_identity": protocol["protocol_identity"], "session_id": "round625-adversarial",
                "sequence": 0, "decision_id": "nonfinite", "effort_n": float("nan"), "duration_s": 0.02,
                "prior_state_identity": initial["state_identity"], "virtual_dispatch_authorized": True,
                "physical_execution_authorized": False,
            },
        }
        refused: dict[str, str] = {}
        for name, request in bad_requests.items():
            response = plant.request(request)
            require(response.get("status") == "refused" and response.get("state_advanced") is False, f"{name} was not refused")
            after = plant.request({"op": "state"})["state"]
            require(after["state_identity"] == initial["state_identity"], f"{name} advanced plant state")
            refused[name] = str(response["error"])
        results["plant_fail_closed"] = refused
    finally:
        plant.close()

    # Every untrusted-process class and replay report must become an exact gateway
    # hold with a persistent latch and no physical authority.
    process_faults = ["crash", "hang", "oversized_output", "malformed_output", "nonfinite_output", "replay"]
    latched: dict[str, str] = {}
    for index, fault in enumerate(process_faults):
        client = round624.Client(args.gateway.resolve(), args.gateway_config.resolve(), "virtual_active", f"round625-fault-{fault}")
        try:
            response = client.request({"op": "external_fault", "source": "reasoner" if index < 5 else "plant", "fault": fault, "now_s": 625.0 + index})
            require(response["latched"] and response["command_family"] == "hold", f"{fault} did not latch exact hold")
            require(response["joint_effort"] == [0.0, 0.0] and response["physical_execution_authorized"] is False, f"{fault} leaked authority/action")
            latched[fault] = response["hazards"][0]
        finally:
            client.close()
    results["gateway_fault_latches"] = latched

    evidence = {
        "schema": "worldmodel.round625-adversarial-matrix.v1",
        "protocol_identity": protocol["protocol_identity"],
        "status": "pass", "results": results,
        "evidence_identity": hashlib.sha256(canonical(results)).hexdigest(),
        "physical_execution_authorized": False,
    }
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round625-adversarial-matrix.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
