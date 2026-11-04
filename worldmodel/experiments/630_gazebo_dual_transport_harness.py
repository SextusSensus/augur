#!/usr/bin/env python3
"""Audit Gate 3: real dual Gazebo Transport / ROS 2 / generated-message flow."""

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
EMBODIMENTS = {
    "arm6_gripper": {
        "world": "arm_reach",
        "command": [0.3, -0.2, 0.25, 0.1, -0.1, 0.15],
        "state_width": 6,
        "joint_topic": "/world/arm_reach/model/arm6_gripper/joint_state",
        "primitive_topics": [
            f"/worldmodel/arm/{name}/cmd_pos"
            for name in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")
        ],
        "ros_primitive_type": "std_msgs/msg/Float64",
        "gz_primitive_type": "gz.msgs.Double",
    },
    "mobile_manipulator": {
        "world": "mobile_push",
        "command": [1.5, 1.5],
        "state_width": 2,
        "joint_topic": "/world/mobile_push/model/mobile_manipulator/joint_state",
        "primitive_topics": ["/worldmodel/mobile/cmd_vel"],
        "ros_primitive_type": "geometry_msgs/msg/Twist",
        "gz_primitive_type": "gz.msgs.Twist",
    },
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def records(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def topic_map(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"(.+) \[(.+)]", line)
        require(match is not None, f"malformed ROS topic inventory line: {line!r}")
        result[match.group(1)] = match.group(2)
    return result


def inspect_endpoints(text: str, expected_type: str, publisher: str, subscriber: str) -> None:
    require(f"Type: {expected_type}" in text, f"missing generated type {expected_type}")
    require("Publisher count: 1" in text and "Subscription count: 1" in text,
            f"{expected_type}: endpoint cardinality is not exactly one-to-one")
    require(f"Node name: {publisher}" in text and f"Node name: {subscriber}" in text,
            f"{expected_type}: expected endpoint nodes absent")
    require("Topic type hash: RIHS01_" in text, f"{expected_type}: ROS type hash absent")


def audit_embodiment(raw: Path, name: str, config: dict[str, Any]) -> dict[str, Any]:
    source = records(raw / f"{name}_source.jsonl")
    adapter = records(raw / f"{name}_adapter.jsonl")
    sink = records(raw / f"{name}_sink.jsonl")
    require(len(source) == 1 and source[0]["event"] == "generated_decision_published",
            f"{name}: expected exactly one generated decision")
    require(source[0]["values"] == config["command"], f"{name}: source command mismatch")

    conversions = [item for item in adapter if item["event"] == "gazebo_state_to_generated"]
    dispatches = [item for item in adapter if item["event"] == "generated_decision_to_gazebo_primitive"]
    require(len(dispatches) == 1 and dispatches[0]["values"] == config["command"],
            f"{name}: generated decision did not dispatch exactly once")
    require(len(conversions) >= 64 and len(sink) >= 64, f"{name}: insufficient live state traffic")
    require(all(len(item["values"]) == config["state_width"] for item in conversions + sink),
            f"{name}: state width mismatch")
    require(all(not item["physical_execution_authorized"] for item in source + adapter + sink),
            f"{name}: virtual run asserted physical authority")
    require(all(all(math.isfinite(value) for value in item["values"]) for item in conversions + sink),
            f"{name}: nonfinite measured state")

    converted_by_cycle = {item["cycle"]: item for item in conversions}
    require(len(converted_by_cycle) == len(conversions), f"{name}: duplicate converted cycle")
    require([item["cycle"] for item in conversions] == list(range(1, len(conversions) + 1)),
            f"{name}: converted cycles are not contiguous")
    for item in sink:
        original = converted_by_cycle.get(item["cycle"])
        require(original is not None, f"{name}: sink accepted an unobserved cycle")
        require(item["receipt"] == original["receipt"] and item["values"] == original["values"],
                f"{name}: generated state changed across DDS")

    initial = conversions[0]["values"]
    final = conversions[-1]["values"]
    max_change = max(abs(after - before) for before, after in zip(initial, final))
    require(max_change >= (0.05 if name == "arm6_gripper" else 1.0),
            f"{name}: no command-dependent measured motion")

    topics = topic_map(raw / f"{name}_ros_topics.txt")
    state_topic = f"/worldmodel/gazebo/{name}/state"
    decision_topic = f"/worldmodel/gazebo/{name}/decision"
    require(topics.get(config["joint_topic"]) == "sensor_msgs/msg/JointState", f"{name}: ROS joint bridge absent")
    require(topics.get(state_topic) == "worldmodel_msgs/msg/StateFrame", f"{name}: generated state topic absent")
    require(topics.get(decision_topic) == "worldmodel_msgs/msg/CommandDecision", f"{name}: generated decision topic absent")
    for topic in config["primitive_topics"]:
        require(topics.get(topic) == config["ros_primitive_type"], f"{name}: primitive ROS topic absent: {topic}")

    nodes = set((raw / f"{name}_ros_nodes.txt").read_text(encoding="utf-8").splitlines())
    require(nodes == {"/ros_gz_bridge", "/round630_command_source", "/round630_generated_state_sink",
                      "/round630_validated_gazebo_adapter"}, f"{name}: unexpected ROS graph: {sorted(nodes)}")
    inspect_endpoints((raw / f"{name}_generated_state_info.txt").read_text(encoding="utf-8"),
                      "worldmodel_msgs/msg/StateFrame", "round630_validated_gazebo_adapter",
                      "round630_generated_state_sink")
    inspect_endpoints((raw / f"{name}_generated_decision_info.txt").read_text(encoding="utf-8"),
                      "worldmodel_msgs/msg/CommandDecision", "round630_command_source",
                      "round630_validated_gazebo_adapter")

    bridge = (raw / f"{name}_ros_gz_bridge.log").read_text(encoding="utf-8")
    require(f"Creating GZ->ROS Bridge: [{config['joint_topic']}" in bridge, f"{name}: GZ->ROS bridge absent")
    for topic in config["primitive_topics"]:
        require(f"Creating ROS->GZ Bridge: [{topic}" in bridge, f"{name}: ROS->GZ bridge absent: {topic}")
    require(f"Passing message from ROS {config['ros_primitive_type']} to Gazebo {config['gz_primitive_type']}" in bridge,
            f"{name}: no primitive crossed ros_gz_bridge")

    gz_topics = set((raw / f"{name}_gz_topics.txt").read_text(encoding="utf-8").splitlines())
    require(config["joint_topic"] in gz_topics, f"{name}: Gazebo state topic absent")
    require(set(config["primitive_topics"]) <= gz_topics, f"{name}: Gazebo command topics absent")
    processes = (raw / f"{name}_processes.txt").read_text(encoding="utf-8")
    require(f"{config['world']}.sdf" in processes and "parameter_bridge" in processes,
            f"{name}: Gazebo or bridge process absent")
    require(all(token in processes for token in ("round630_validated_adapter", "round630_state_sink",
                                                  "round630_command_source")), f"{name}: generated-interface process absent")
    other = "mobile_manipulator" if name == "arm6_gripper" else "arm6_gripper"
    require(other not in processes, f"{name}: other embodiment leaked into live process evidence")
    post = (raw / f"{name}_post_cleanup_processes.txt").read_text(encoding="utf-8")
    require(not re.search(rf"{config['world']}\.sdf|round630_(validated|state|command)|parameter_bridge", post),
            f"{name}: component survived cleanup")

    return {
        "converted_state_frames": len(conversions),
        "accepted_generated_state_frames": len(sink),
        "generated_decisions": len(source),
        "primitive_dispatches": len(dispatches),
        "maximum_observed_state_change": max_change,
        "ros_nodes": len(nodes),
        "ros_topics": len(topics),
        "gazebo_topics": len(gz_topics),
        "receipt_preserving_sink_frames": len(sink),
        "process_group_cleanup_verified": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "round-630-gazebo-dual-transport-raw")
    parser.add_argument("--source", type=Path, default=ROOT / "integrations" / "round630_gazebo" / "ros_ws" / "src" / "worldmodel_gazebo_bridge" / "worldmodel_gazebo_bridge" / "transport_nodes.py")
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    source_text = args.source.read_text(encoding="utf-8")
    require("from worldmodel_ros_bridge.validation import" in source_text,
            "generated message validation is not bound")
    require("from sensor_msgs.msg import JointState" in source_text and "from worldmodel_msgs.msg import" in source_text,
            "adapter endpoints are not typed")
    require(not any(token in source_text for token in ("gz.transport", "subprocess", "set_pose", "set_state", "socket.")),
            "adapter contains a transport or direct-state bypass")

    image = json.loads(subprocess.run(["docker", "image", "inspect", args.image], check=True,
                                      capture_output=True, text=True).stdout)[0]
    audits = {name: audit_embodiment(args.raw, name, config) for name, config in EMBODIMENTS.items()}
    raw_files = sorted(path for path in args.raw.iterdir() if path.is_file())
    raw_hash = hashlib.sha256(b"".join(path.name.encode() + b"\0" + path.read_bytes() for path in raw_files)).hexdigest()
    result = {
        "schema": "worldmodel.round630.gazebo-dual-transport-evidence.v1",
        "status": "pass",
        "seal_gate": 3,
        "seal_gate_closed": True,
        "image_id": image["Id"],
        "transport_chain": ["gazebo_transport", "ros_gz_bridge", "ros2_dds", "worldmodel_generated_interfaces"],
        "embodiments": audits,
        "introspected_generated_publishers": 4,
        "introspected_generated_subscribers": 4,
        "transport_bypass_channels": 0,
        "direct_state_mutations": 0,
        "raw_files": len(raw_files),
        "raw_evidence_sha256": raw_hash,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
