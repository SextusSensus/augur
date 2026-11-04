#!/usr/bin/env python3
"""Independently audit Round 630 Gate 5 reach and contact-push tasks."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def events(items: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    return [item for item in items if item.get("event") == name]


def last_named_pose(path: Path, target: str) -> dict[str, list[float]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    found: list[dict[str, list[float]]] = []
    index = 0
    while index < len(lines):
        if lines[index].strip() != "pose {":
            index += 1
            continue
        depth = 1; block = [lines[index]]; index += 1
        while index < len(lines) and depth:
            line = lines[index]; block.append(line)
            depth += line.count("{") - line.count("}"); index += 1
        text = "\n".join(block)
        match = re.search(r'^\s*name:\s*"([^"]+)"', text, re.MULTILINE)
        if not match or match.group(1) != target:
            continue
        def vector(section: str, names: tuple[str, ...], defaults: tuple[float, ...]) -> list[float]:
            section_match = re.search(rf"{section}\s*\{{(.*?)\}}", text, re.DOTALL)
            require(section_match is not None, f"{path}: {target} missing {section}")
            body = section_match.group(1); result = []
            for name, default in zip(names, defaults):
                value = re.search(rf"\b{name}:\s*([-+0-9.eE]+)", body)
                result.append(float(value.group(1)) if value else default)
            return result
        found.append({"position": vector("position", ("x", "y", "z"), (0.0, 0.0, 0.0)),
                      "orientation": vector("orientation", ("x", "y", "z", "w"), (0.0, 0.0, 0.0, 1.0))})
    require(bool(found), f"{path}: pose {target} absent")
    return found[-1]


def quat_multiply(a: list[float], b: list[float]) -> list[float]:
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx + ax*bw + ay*bz - az*by,
            aw*by - ax*bz + ay*bw + az*bx,
            aw*bz + ax*by - ay*bx + az*bw,
            aw*bw - ax*bx - ay*by - az*bz]


def quat_rotate(q: list[float], point: list[float]) -> list[float]:
    conjugate = [-q[0], -q[1], -q[2], q[3]]
    rotated = quat_multiply(quat_multiply(q, [*point, 0.0]), conjugate)
    return rotated[:3]


def world_pose(parent: dict[str, list[float]], child: dict[str, list[float]]) -> dict[str, list[float]]:
    rotated = quat_rotate(parent["orientation"], child["position"])
    return {"position": [a + b for a, b in zip(parent["position"], rotated)],
            "orientation": quat_multiply(parent["orientation"], child["orientation"])}


def quaternion_error(a: list[float], b: list[float]) -> float:
    dot = min(1.0, abs(sum(x*y for x, y in zip(a, b))))
    return 2.0 * math.acos(dot)


def one(items: list[dict[str, Any]], event: str, cycle: int | None = None) -> dict[str, Any]:
    selected = events(items, event)
    if cycle is not None:
        selected = [item for item in selected if item.get("cycle") == cycle]
    require(len(selected) == 1, f"{event} cycle={cycle}: expected one, got {len(selected)}")
    return selected[0]


def audit_lineage(raw: Path, embodiment: str, cycles: list[int]) -> dict[str, Any]:
    policy = read_jsonl(raw / f"{embodiment}_policy.jsonl")
    gateway = read_jsonl(raw / f"{embodiment}_gateway.jsonl")
    adapter = read_jsonl(raw / f"{embodiment}_adapter.jsonl")
    require(all(item.get("physical_execution_authorized") is False for item in policy + gateway + adapter),
            f"{embodiment}: authority boundary violated")
    measured = {item["receipt"]: item for item in events(adapter, "gazebo_state_to_generated")}
    require(len(measured) == len(events(adapter, "gazebo_state_to_generated")),
            f"{embodiment}: duplicate state receipt")
    for cycle in cycles:
        proposal = one(policy, "task_proposal_published", cycle)
        command = one(gateway, "command_published", cycle)
        dispatch = one(adapter, "generated_decision_to_gazebo_primitive", cycle)
        adapter_ack = one(adapter, "command_acknowledgement_published", cycle)
        gateway_ack = one(gateway, "acknowledgement_accepted", cycle)
        adapter_outcome = one(adapter, "measured_outcome_published", cycle)
        gateway_outcome = one(gateway, "outcome_accepted", cycle)
        require(proposal["state_receipt"] in measured, f"{embodiment} {cycle}: proposal state not measured")
        require(command["state_receipt"] == proposal["state_receipt"] and
                command["proposal_sha256"] == proposal["proposal_sha256"], f"{embodiment} {cycle}: proposal lineage")
        require(dispatch["decision_sha256"] == command["decision_sha256"], f"{embodiment} {cycle}: dispatch lineage")
        require(adapter_ack["device_receipt"] == gateway_ack["device_receipt"] == adapter_outcome["device_receipt"],
                f"{embodiment} {cycle}: device receipt lineage")
        require(adapter_outcome["outcome_sha256"] == gateway_outcome["outcome_sha256"],
                f"{embodiment} {cycle}: outcome lineage")
        require(adapter_outcome["state_receipt"] in measured and
                measured[adapter_outcome["state_receipt"]]["values"] == adapter_outcome["values"] == gateway_outcome["values"],
                f"{embodiment} {cycle}: outcome not measured")
    return {"cycles": cycles, "exact_lineages": len(cycles), "measured_states": len(measured)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "round-630-gazebo-reach-push-raw")
    parser.add_argument("--contract", type=Path, default=ROOT / "specs" / "round630_gate5_reach_push_task_contract.json")
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(); contract = json.loads(args.contract.read_text(encoding="utf-8"))
    arm_contract = contract["arm6_gripper"]; mobile_contract = contract["mobile_manipulator"]

    arm_policy = read_jsonl(args.raw / "arm6_gripper_policy.jsonl")
    arm_adapter = read_jsonl(args.raw / "arm6_gripper_adapter.jsonl")
    arm_complete = one(arm_policy, "task_complete")
    target_joints = arm_contract["command_joint_position_rad"]
    joint_error = max(abs(a-b) for a, b in zip(arm_complete["values"], target_joints))
    require(joint_error <= arm_contract["maximum_joint_error_rad"], "arm joint target error")
    arm_states = events(arm_adapter, "gazebo_state_to_generated")
    require(all(all(math.isfinite(value) for value in item["raw_positions"] + item["raw_velocities"] + item["raw_efforts"])
                for item in arm_states), "arm nonfinite telemetry")
    velocity_limits = [2.0, 2.0, 2.5, 3.0, 3.0, 3.0]
    effort_limits = [80.0, 80.0, 60.0, 20.0, 20.0, 20.0]
    max_velocities = [max(abs(item["raw_velocities"][i]) for item in arm_states) for i in range(6)]
    max_efforts = [max(abs(item["raw_efforts"][i]) for item in arm_states) for i in range(6)]
    require(all(value <= limit + 1e-9 for value, limit in zip(max_velocities, velocity_limits)), "arm velocity bound")
    require(all(value <= limit + 1e-9 for value, limit in zip(max_efforts, effort_limits)), "arm effort bound")
    model = last_named_pose(args.raw / "arm6_gripper_final_pose.pbtxt", "arm6_gripper")
    gripper = last_named_pose(args.raw / "arm6_gripper_final_pose.pbtxt", "gripper_frame")
    gripper_world = world_pose(model, gripper)
    position_error = math.dist(gripper_world["position"], arm_contract["target_position_m"])
    orientation_error = quaternion_error(gripper_world["orientation"], arm_contract["target_orientation_xyzw"])
    require(position_error <= arm_contract["maximum_position_error_m"], "arm end-effector position error")
    require(orientation_error <= arm_contract["maximum_orientation_error_rad"], "arm end-effector orientation error")

    mobile_policy = read_jsonl(args.raw / "mobile_manipulator_policy.jsonl")
    mobile_adapter = read_jsonl(args.raw / "mobile_manipulator_adapter.jsonl")
    mobile_complete = one(mobile_policy, "task_complete")
    final_object = last_named_pose(args.raw / "mobile_manipulator_final_pose.pbtxt", "push_object")
    initial_object = last_named_pose(args.raw / "mobile_manipulator_initial_pose.pbtxt", "push_object")
    x, y, z = final_object["position"]; goal = mobile_contract["goal_region"]
    tilt = 2.0 * math.acos(min(1.0, abs(final_object["orientation"][3])))
    require(goal["x_m"][0] <= x <= goal["x_m"][1] and abs(y) <= goal["maximum_abs_y_m"] and
            goal["z_m"][0] <= z <= goal["z_m"][1] and tilt <= goal["maximum_orientation_tilt_rad"],
            "object outside final goal region")
    require(math.dist(initial_object["position"], mobile_contract["initial_object_position_m"]) <= 0.002,
            "object initial pose mismatch")
    require(x - initial_object["position"][0] >= 0.38, "object displacement too small")
    required_pair = "|".join(sorted(mobile_contract["required_contact_pair"]))
    require(required_pair in mobile_complete["contact_pairs"] and mobile_complete["contact_messages"] > 0,
            "required measured contact absent")
    contact_raw = (args.raw / "mobile_manipulator_contacts.pbtxt").read_text(encoding="utf-8")
    require(len(contact_raw) > 0 and all(name in contact_raw for name in mobile_contract["required_contact_pair"]),
            "raw Gazebo contact evidence absent")
    require(mobile_complete["robot_ground_truth_speed_m_s"] <= mobile_contract["settled_base_linear_speed_m_s"] and
            mobile_complete["ground_truth_settled_frames"] >= 20, "robot did not physically settle")
    mobile_states = events(mobile_adapter, "gazebo_state_to_generated")
    wheel_speed = max(abs(item["raw_velocities"][i]) for item in mobile_states for i in range(2))
    wheel_effort = max(abs(item["raw_efforts"][i]) for item in mobile_states for i in range(2))
    require(wheel_speed <= 12.0 + 1e-9 and wheel_effort <= 15.0 + 1e-9, "wheel actuator bound")

    for embodiment in ("arm6_gripper", "mobile_manipulator"):
        require((args.raw / f"{embodiment}_adapter.log").read_text(encoding="utf-8") == "" and
                (args.raw / f"{embodiment}_gateway.log").read_text(encoding="utf-8") == "" and
                (args.raw / f"{embodiment}_policy.log").read_text(encoding="utf-8") == "", f"{embodiment}: node log")
        post = (args.raw / f"{embodiment}_post_cleanup_processes.txt").read_text(encoding="utf-8")
        require(not re.search(r"round630_(validated|lifecycle|reach)|parameter_bridge|gz topic -e", post),
                f"{embodiment}: process survived cleanup")

    source = "\n".join(path.read_text(encoding="utf-8") for path in (
        ROOT / "integrations/round630_gazebo/models/arm6_gripper/model.sdf",
        ROOT / "integrations/round630_gazebo/models/mobile_manipulator/model.sdf",
        ROOT / "integrations/round630_gazebo/worlds/mobile_push.sdf",
        ROOT / "integrations/round630_gazebo/ros_ws/src/worldmodel_gazebo_bridge/worldmodel_gazebo_bridge/transport_nodes.py"))
    require(not re.search(r"set.entity.pose|pose.command|state.playback", source, re.IGNORECASE), "direct state mutation path")
    lineages = {"arm6_gripper": audit_lineage(args.raw, "arm6_gripper", [1]),
                "mobile_manipulator": audit_lineage(args.raw, "mobile_manipulator", [1, 2])}
    image = json.loads(subprocess.run(["docker", "image", "inspect", args.image], check=True,
                                      capture_output=True, text=True).stdout)[0]
    raw_files = sorted(path for path in args.raw.iterdir() if path.is_file())
    result = {
        "schema": "worldmodel.round630.gazebo-reach-push-task-evidence.v1", "status": "pass",
        "seal_gate": 5, "seal_gate_closed": True, "image_id": image["Id"],
        "arm6_gripper": {"joint_error_rad": joint_error, "end_effector_world_position_m": gripper_world["position"],
            "end_effector_world_orientation_xyzw": gripper_world["orientation"], "position_error_m": position_error,
            "orientation_error_rad": orientation_error, "maximum_joint_velocities_rad_s": max_velocities,
            "maximum_joint_efforts_nm": max_efforts},
        "mobile_manipulator": {"initial_object_position_m": initial_object["position"],
            "final_object_position_m": final_object["position"], "object_displacement_x_m": x-initial_object["position"][0],
            "object_tilt_rad": tilt, "required_contact_pair": required_pair,
            "contact_messages": mobile_complete["contact_messages"], "maximum_contact_depth_m": mobile_complete["maximum_contact_depth_m"],
            "settled_ground_truth_speed_m_s": mobile_complete["robot_ground_truth_speed_m_s"],
            "maximum_wheel_speed_rad_s": wheel_speed, "maximum_wheel_effort_nm": wheel_effort},
        "lineage": lineages, "direct_state_mutation_paths": 0, "physical_execution_authorized": False,
        "raw_files": len(raw_files), "raw_evidence_sha256": hashlib.sha256(b"".join(
            path.name.encode()+b"\0"+path.read_bytes() for path in raw_files)).hexdigest(),
    }
    result["evidence_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
