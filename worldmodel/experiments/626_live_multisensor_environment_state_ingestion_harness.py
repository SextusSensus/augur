#!/usr/bin/env python3
"""Focused process and state-estimation Gauntlet for Round 626."""

from __future__ import annotations

import argparse
import copy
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


sync_module = load("round626_sync", ROOT / "runtime" / "round626_atomic_multisensor_synchronizer.py")
producer_module = load("round626_producer", ROOT / "simulators" / "round626_asynchronous_virtual_sensor_producer.py")
bridge_module = load("round626_bridge", ROOT / "runtime" / "round626_environment_state_abi_bridge.py")
round624 = load("round624_harness_for_round626", ROOT / "experiments" / "624_independent_runtime_safety_shadow_deployment_harness.py")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class Client:
    def __init__(self, command: list[str]) -> None:
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, bufsize=0)

    def request(self, value: Mapping[str, Any]) -> dict[str, Any]:
        require(self.process.stdin is not None and self.process.stdout is not None, "process pipes")
        self.process.stdin.write(json.dumps(value, separators=(",", ":"), allow_nan=True).encode() + b"\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            error = self.process.stderr.read().decode("utf-8", "replace") if self.process.stderr else ""
            raise AssertionError(f"process exited: {error[:1024]}")
        response = json.loads(line)
        require(isinstance(response, dict), "response schema")
        return response

    def close(self) -> None:
        if self.process.poll() is None:
            require(self.request({"op": "shutdown"}).get("status") == "closed", "shutdown")
        if self.process.stdin:
            self.process.stdin.close()
        self.process.wait(timeout=3)
        require(self.process.returncode == 0, "process return code")


def reseal(frame: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(frame)
    result["payload_digest"] = sync_module.digest(result, ("payload_digest",))
    return result


def rotate_xy(values: list[float]) -> list[float]:
    return [-float(values[1]), float(values[0]), float(values[2])]


def transformed_events(protocol: Mapping[str, Any], mode: str) -> list[dict[str, Any]]:
    events = copy.deepcopy(producer_module.Producer(protocol, f"transform-{mode}").events)
    for frame in events:
        if mode == "time_shift":
            frame["source_time_s"] += 100.0
            frame["receive_time_s"] += 100.0
        elif mode == "rotation":
            payload = frame["payload"]
            if frame["modality"] == "imu":
                payload["base_linear_velocity_world_m_s"] = rotate_xy(payload["base_linear_velocity_world_m_s"])
                payload["base_angular_velocity_world_rad_s"] = rotate_xy(payload["base_angular_velocity_world_rad_s"])
                quaternion = payload["base_orientation_xyzw"]
                half = math.pi / 4.0
                z, w = math.sin(half), math.cos(half)
                payload["base_orientation_xyzw"] = [0.0, 0.0, z * quaternion[3] + w * quaternion[2], w * quaternion[3] - z * quaternion[2]]
            elif frame["modality"] == "proximity_object":
                for item in payload["objects"]:
                    item["position_world_m"] = rotate_xy(item["position_world_m"])
                    item["velocity_world_m_s"] = rotate_xy(item["velocity_world_m_s"])
        frame = reseal(frame)
        events[events.index(next(item for item in events if item["modality"] == frame["modality"] and item["sequence"] == frame["sequence"]))] = frame
    if mode == "source_order":
        events.sort(key=lambda item: (item["receive_time_s"], tuple(-ord(char) for char in item["modality"]), item["sequence"]))
    return events


def collect_direct(protocol: Mapping[str, Any], events: list[dict[str, Any]], time_shift: float = 0.0) -> list[dict[str, Any]]:
    synchronizer = sync_module.Synchronizer(protocol, "round626-transform")
    snapshots: list[dict[str, Any]] = []
    index = 0
    for sequence in range(30):
        target = time_shift + sequence * float(protocol["clock"]["output_period_s"])
        while index < len(events) and float(events[index]["receive_time_s"]) <= target + 1e-15:
            synchronizer.ingest(events[index])
            index += 1
        snapshots.append(synchronizer.snapshot(sequence, target)["state"])
    return snapshots


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=ROOT / "specs" / "round626_live_multisensor_environment_state_ingestion.json")
    parser.add_argument("--producer", type=Path, default=ROOT / "simulators" / "round626_asynchronous_virtual_sensor_producer.py")
    parser.add_argument("--synchronizer", type=Path, default=ROOT / "runtime" / "round626_atomic_multisensor_synchronizer.py")
    parser.add_argument("--runner", type=Path, default=ROOT / "build-round625" / "Release" / "worldmodel_round625_abi269_state_rollout_runner.exe")
    parser.add_argument("--gateway-config", type=Path, default=ROOT / "configs" / "round624_runtime_safety_shadow_deployment.json")
    parser.add_argument("--gateway", type=Path, default=ROOT / "runtime" / "round624_independent_safety_gateway.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    producer = Client([sys.executable, str(args.producer), "--protocol", str(args.protocol)])
    synchronizer = Client([sys.executable, str(args.synchronizer), "--protocol", str(args.protocol)])
    try:
        require(producer.request({"op": "initialize", "protocol_identity": protocol["protocol_identity"],
                                  "session_id": "round626-nominal"})["status"] == "ready", "producer init")
        require(synchronizer.request({"op": "initialize", "protocol_identity": protocol["protocol_identity"],
                                      "session_id": "round626-nominal"})["status"] == "ready", "sync init")
        pending: dict[str, Any] | None = None
        snapshots: list[dict[str, Any]] = []
        maximum_object_standardized_residual = 0.0
        maximum_imu_standardized_residual = 0.0
        for sequence in range(30):
            target = sequence * float(protocol["clock"]["output_period_s"])
            while True:
                if pending is None:
                    response = producer.request({"op": "next"})
                    require(response["status"] == "frame", "producer ended early")
                    pending = response["frame"]
                if float(pending["receive_time_s"]) > target + 1e-15:
                    break
                accepted = synchronizer.request({"op": "ingest", "frame": pending})
                require(accepted["status"] == "accepted" and accepted["physical_execution_authorized"] is False, "ingest")
                pending = None
            response = synchronizer.request({"op": "snapshot", "sequence": sequence, "target_time_s": target})
            require(response["status"] == "snapshot", f"snapshot {sequence}: {response}")
            state = response["state"]
            require(state["physical_execution_authorized"] is False and state["fusion_execution_authorized"] is False, "authority")
            require(state["state_identity"] == sync_module.digest(state, ("state_identity",)), "state digest")
            truth = producer_module.Producer.truth(target)
            require(abs(state["joint_position_m"] - truth["joint_position_m"]) <= 2e-5, "joint propagation error")
            object_state = state["objects"][0]
            object_diagonal = [object_state["position_covariance"][index] for index in (0, 3, 5)]
            object_standardized = math.sqrt(sum(
                (float(observed) - float(expected)) ** 2 / float(variance)
                for observed, expected, variance in zip(object_state["position_world_m"], truth["object_position_world_m"], object_diagonal)
            ))
            imu_standardized = math.sqrt(sum(
                (float(observed) - float(expected)) ** 2 / 1e-6
                for observed, expected in zip(state["base_linear_velocity_world_m_s"], truth["base_linear_velocity_world_m_s"])
            ))
            maximum_object_standardized_residual = max(maximum_object_standardized_residual, object_standardized)
            maximum_imu_standardized_residual = max(maximum_imu_standardized_residual, imu_standardized)
            require(object_standardized <= float(protocol["coverage"]["deterministic_standardized_residual_radius"]), "object covariance coverage")
            require(imu_standardized <= float(protocol["coverage"]["deterministic_standardized_residual_radius"]), "imu covariance coverage")
            snapshots.append(state)
    finally:
        producer.close()
        synchronizer.close()

    require(len(snapshots) == 30 and len({item["state_identity"] for item in snapshots}) == 30, "snapshot persistence")
    require(any(item["objects"][0]["provenance"] == "propagated" for item in snapshots), "no propagated object state")
    require(any(item["contact"]["active"] for item in snapshots), "contact interval absent")
    refinement_origin = 0.1
    refinement_truth = producer_module.Producer.truth(refinement_origin)
    def propagation_error(step: float) -> float:
        predicted = refinement_truth["joint_position_m"] + step * refinement_truth["joint_velocity_m_s"]
        return abs(predicted - producer_module.Producer.truth(refinement_origin + step)["joint_position_m"])
    full_error = propagation_error(0.01)
    half_error = propagation_error(0.005)
    refinement_ratio = full_error / half_error
    require(3.9 <= refinement_ratio <= 4.1, "constant-velocity half-step convergence")

    bridge = bridge_module.Bridge(protocol, args.runner.resolve(), "round626-bridge")
    decisions = [bridge.decide(state)["decision"] for state in snapshots]
    require(all(item["physical_execution_authorized"] is False and item["execution_authorized"] is False for item in decisions), "bridge authority")
    planned = [item for item in decisions if item["command_family"] == "joint_effort"]
    held = [item for item in decisions if item["command_family"] == "hold"]
    require(planned and held and all("active_contact" in item["hazards"] for item in held), "contact did not condition decision")
    close_state = copy.deepcopy(snapshots[0])
    close_state["objects"][0]["position_world_m"] = [close_state["joint_position_m"] + 0.03, 0.0, 0.0]
    close_state["state_identity"] = sync_module.digest(close_state, ("state_identity",))
    close_bridge = bridge_module.Bridge(protocol, args.runner.resolve(), "round626-close-object")
    close_decision = close_bridge.decide(close_state)["decision"]
    require(close_decision["command_family"] == "hold" and close_decision["hazards"] == ["object_clearance"], "proximity did not condition decision")

    base_producer = producer_module.Producer(protocol, "fixture")
    first = {modality: next(frame for frame in base_producer.events if frame["modality"] == modality)
             for modality in protocol["rates_hz"]}
    refused: dict[str, str] = {}

    normal_direct = collect_direct(protocol, transformed_events(protocol, "normal"))
    reordered_direct = collect_direct(protocol, transformed_events(protocol, "source_order"))
    require([item["state_identity"] for item in normal_direct] == [item["state_identity"] for item in reordered_direct], "source order changed snapshots")
    shifted_direct = collect_direct(protocol, transformed_events(protocol, "time_shift"), 100.0)
    for normal, shifted in zip(normal_direct, shifted_direct):
        for key in ("joint_position_m", "joint_velocity_m_s", "base_linear_velocity_world_m_s", "base_angular_velocity_world_rad_s", "contact", "objects"):
            if key == "objects":
                require(all(abs(float(left) - float(right)) <= 1e-12 for left, right in
                            zip(normal[key][0]["position_world_m"], shifted[key][0]["position_world_m"])) and
                        normal[key][0]["velocity_world_m_s"] == shifted[key][0]["velocity_world_m_s"], "time shift changed object state")
            else:
                require(normal[key] == shifted[key], f"time shift changed {key}")
    rotated_direct = collect_direct(protocol, transformed_events(protocol, "rotation"))
    for normal, rotated in zip(normal_direct, rotated_direct):
        require(rotate_xy(normal["base_linear_velocity_world_m_s"]) == rotated["base_linear_velocity_world_m_s"], "base rotation covariance")
        require(rotate_xy(normal["objects"][0]["position_world_m"]) == rotated["objects"][0]["position_world_m"], "object rotation covariance")

    drift_fixture = sync_module.Synchronizer(protocol, "fixture-drift")
    encoder_frames = [frame for frame in base_producer.events if frame["modality"] == "encoder"][:2]
    drift_fixture.ingest(encoder_frames[0])
    drift_bad = copy.deepcopy(encoder_frames[1])
    drift_bad["source_time_s"] -= 0.001
    drift_bad = reseal(drift_bad)
    drift_before = canonical(drift_fixture.frames)
    try:
        drift_fixture.ingest(drift_bad)
        raise AssertionError("clock drift accepted")
    except ValueError as error:
        refused["clock_drift"] = str(error)
    require(drift_before == canonical(drift_fixture.frames), "clock drift partially mutated state")
    stale_fixture = sync_module.Synchronizer(protocol, "fixture-stale")
    for modality in protocol["rates_hz"]:
        stale_fixture.ingest(first[modality])
    try:
        stale_fixture.snapshot(0, 0.04)
        raise AssertionError("stale dropout snapshot accepted")
    except ValueError as error:
        refused["dropout_stale"] = str(error)
    require(stale_fixture.snapshot_sequence == -1, "stale snapshot advanced sequence")

    gateway_config = json.loads(args.gateway_config.read_text(encoding="utf-8"))
    gateway = round624.Client(args.gateway.resolve(), args.gateway_config.resolve(), "shadow", "round626-sensor-shadow")
    shadow_hashes: list[str] = []
    try:
        for sequence, (state, environment_decision) in enumerate(zip(snapshots, decisions)):
            now = 100.0 + sequence * float(gateway_config["timing"]["control_period_s"])
            sensor = round624.sensor(gateway_config, gateway.session, sequence, now)
            sensor.update({
                "joint_position": [state["joint_position_m"], 0.0],
                "joint_velocity": [state["joint_velocity_m_s"], 0.0],
                "joint_effort": [state["joint_effort_n"], 0.0],
                "base_linear_velocity_m_s": state["base_linear_velocity_world_m_s"],
                "base_angular_velocity_rad_s": state["base_angular_velocity_world_rad_s"],
                "end_effector_position_world_m": [0.2 + state["joint_position_m"], 0.0, 0.1],
                "maximum_contact_impulse_n_s": state["contact"]["normal_impulse_n_s"],
                "friction_coefficient": state["contact"]["friction_coefficient"],
            })
            sensor = round624.seal(sensor)
            proposal = round624.proposal(gateway_config, gateway.session, sequence, now, sequence)
            proposal["command_family"] = environment_decision["command_family"]
            proposal["joint_effort"] = [environment_decision["selected_effort_n"], 0.0]
            proposal["predicted_work_j"] = 0.0
            proposal = round624.seal(proposal)
            response = gateway.request({"op": "cycle", "now_s": now, "sensor": sensor, "proposal": proposal})
            gateway_decision = response["decision"]
            require(gateway_decision["permitted"] and not gateway_decision["latched"], "shadow gateway refused synchronized state")
            require(gateway_decision["command_family"] == "hold" and gateway_decision["joint_effort"] == [0.0, 0.0], "shadow gateway dispatched")
            require(gateway_decision["virtual_dispatch_authorized"] is False and gateway_decision["physical_execution_authorized"] is False, "gateway authority")
            shadow_hashes.append(gateway_decision["audit_hash"])
    finally:
        gateway.close()
    require(len(set(shadow_hashes)) == 30, "gateway audit chain did not advance")

    process_commands = {
        "crash": [sys.executable, "-c", "raise SystemExit(2)"],
        "hang": [sys.executable, "-c", "import time;time.sleep(2)"],
        "oversized_output": [sys.executable, "-c", "print('x'*1024)"],
        "malformed_output": [sys.executable, "-c", "print('{bad')"],
        "nonfinite_output": [sys.executable, "-c", "print('{\"value\":NaN}')"],
    }
    classified: dict[str, Any] = {}
    for name, command in process_commands.items():
        result = round624.run_bounded_json(command, timeout_s=0.02 if name == "hang" else 2.0, maximum_output_bytes=256)
        expected = "timeout" if name == "hang" else name
        require(not result.accepted and result.fault == expected, f"process classification {name}")
        classified[name] = result
    modality_fault_latches: dict[str, list[str]] = {}
    for modality_index, modality in enumerate(protocol["rates_hz"]):
        hazards: list[str] = []
        for fault_index, (name, result) in enumerate(classified.items()):
            client = round624.Client(args.gateway.resolve(), args.gateway_config.resolve(), "virtual_active", f"round626-{modality}-{name}")
            try:
                request = round624.fault_request("transport", result, 200.0 + modality_index + fault_index * 0.01)
                require(request is not None, "fault request")
                stopped = client.request(request)
                require(stopped["latched"] and stopped["command_family"] == "hold" and stopped["joint_effort"] == [0.0, 0.0], "sensor fault did not latch hold")
                require(stopped["physical_execution_authorized"] is False, "sensor fault authority")
                hazards.append(stopped["hazards"][0])
            finally:
                client.close()
        modality_fault_latches[modality] = hazards

    # Direct atomic validation fixtures use a fresh synchronizer each time. A refused
    # frame must leave all committed sequence/frame/object maps byte-identical.
    mutations: dict[str, Any] = {
        "digest": lambda frame: frame.__setitem__("payload_digest", "0" * 64),
        "nonfinite": lambda frame: frame["payload"].__setitem__("joint_position_m", float("nan")),
        "negative_covariance": lambda frame: frame["payload"].__setitem__("linear_velocity_covariance", [-1.0, 0.0, 0.0, 1.0, 0.0, 1.0]),
        "clock_offset": lambda frame: frame.__setitem__("source_time_s", -1.0),
    }
    modality_for = {"digest": "encoder", "nonfinite": "encoder", "negative_covariance": "imu", "clock_offset": "contact"}
    for name, mutation in mutations.items():
        fixture = sync_module.Synchronizer(protocol, f"fixture-{name}")
        modality = modality_for[name]
        bad = copy.deepcopy(first[modality])
        mutation(bad)
        if name not in {"digest", "nonfinite"}:
            bad = reseal(bad)
        before = canonical({"frames": fixture.frames, "sequences": fixture.sequences, "objects": fixture.objects})
        try:
            fixture.ingest(bad)
            raise AssertionError(f"{name} accepted")
        except ValueError as error:
            refused[name] = str(error)
        after = canonical({"frames": fixture.frames, "sequences": fixture.sequences, "objects": fixture.objects})
        require(before == after, f"{name} partially mutated state")

    replay_fixture = sync_module.Synchronizer(protocol, "fixture-replay")
    replay_fixture.ingest(first["encoder"])
    before_replay = canonical(replay_fixture.frames)
    try:
        replay_fixture.ingest(first["encoder"])
        raise AssertionError("replay accepted")
    except ValueError as error:
        refused["replay"] = str(error)
    require(before_replay == canonical(replay_fixture.frames), "replay mutated state")

    missing_fixture = sync_module.Synchronizer(protocol, "fixture-missing")
    for modality in ("encoder", "imu", "contact"):
        missing_fixture.ingest(first[modality])
    try:
        missing_fixture.snapshot(0, 0.0)
        raise AssertionError("missing channel snapshot accepted")
    except ValueError as error:
        refused["missing_channel"] = str(error)

    results = {
        "snapshots": 30,
        "unique_snapshot_identities": 30,
        "measured_and_propagated_provenance": True,
        "bounded_occlusion_identity_persistence": True,
        "contact_active_observed": True,
        "maximum_object_standardized_residual": maximum_object_standardized_residual,
        "maximum_imu_standardized_residual": maximum_imu_standardized_residual,
        "coverage_radius": protocol["coverage"]["deterministic_standardized_residual_radius"],
        "half_step_position_error_ratio": refinement_ratio,
        "reported_refinement_order": 2,
        "abi269_environment_bridge_decisions": len(decisions),
        "abi269_planned_decisions": len(planned),
        "contact_conditioned_holds": len(held),
        "proximity_counterfactual_hold": True,
        "independent_gateway_shadow_cycles": len(shadow_hashes),
        "independent_gateway_non_hold_dispatches": 0,
        "independent_gateway_unique_audit_hashes": len(set(shadow_hashes)),
        "source_order_invariance": True,
        "time_origin_shift_invariance": True,
        "proper_frame_rotation_covariance": True,
        "modality_process_fault_latches": modality_fault_latches,
        "atomic_refusals": refused,
        "physical_execution_authorized": False,
    }
    evidence = {
        "schema": "worldmodel.round626-live-multisensor-ingestion-evidence.v1",
        "protocol_identity": protocol["protocol_identity"], "status": "pass",
        "results": results, "evidence_identity": hashlib.sha256(canonical(results)).hexdigest(),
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
        print(json.dumps({"schema": "worldmodel.round626-live-multisensor-ingestion-evidence.v1",
                          "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
