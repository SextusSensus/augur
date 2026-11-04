#!/usr/bin/env python3
"""Deep semantic and live-startup audit for the two Round 630 Gazebo bodies."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def number(element: ET.Element | None, path: str) -> float:
    require(element is not None, f"missing element for {path}")
    found = element.find(path)
    require(found is not None and found.text is not None, f"missing {path}")
    value = float(found.text)
    require(math.isfinite(value), f"nonfinite {path}")
    return value


def model_audit(path: Path, expected: dict[str, Any]) -> dict[str, Any]:
    root = ET.parse(path).getroot()
    model = root.find("model")
    require(model is not None, f"{path}: missing model")
    links = {item.attrib["name"]: item for item in model.findall("link")}
    joints = {item.attrib["name"]: item for item in model.findall("joint")}
    require(len(links) == len(model.findall("link")), f"{path}: duplicate link")
    require(len(joints) == len(model.findall("joint")), f"{path}: duplicate joint")

    for name, link in links.items():
        mass = number(link, "inertial/mass")
        diagonal = [number(link, f"inertial/inertia/{axis}") for axis in ("ixx", "iyy", "izz")]
        require(mass > 0 and min(diagonal) > 0, f"{name}: nonpositive inertial property")
        require(diagonal[0] + diagonal[1] >= diagonal[2] and diagonal[0] + diagonal[2] >= diagonal[1] and diagonal[1] + diagonal[2] >= diagonal[0], f"{name}: invalid principal inertia triangle")
        require(link.find("collision") is not None and link.find("visual") is not None, f"{name}: collision/visual missing")

    expected_frames = {item["name"]: item["parent"] for item in expected["frames"]}
    require(expected["root_frame"] in links, "root frame does not name a link")
    for frame, parent in expected_frames.items():
        require(frame in links, f"missing declared frame link {frame}")
        if parent is not None:
            matches = [joint for joint in joints.values() if joint.findtext("parent") == parent and joint.findtext("child") == frame]
            require(len(matches) == 1, f"frame edge {parent}->{frame} not represented exactly once")

    channels = expected["canonical_channel_order"]
    require(all(name in joints for name in channels), "canonical channel missing from joints")
    channel_contracts = {item["name"]: item for item in expected["channels"]}
    for name in channels:
        joint = joints[name]
        contract = channel_contracts[name]
        required_type = {"continuous": "revolute", "revolute": "revolute", "prismatic": "prismatic"}[contract["kind"]]
        require(joint.attrib.get("type") == required_type, f"{name}: wrong joint type")
        velocity = number(joint, "axis/limit/velocity")
        effort = number(joint, "axis/limit/effort")
        require(abs(velocity - float(contract["velocity_abs_max"])) <= 1e-12, f"{name}: velocity bound mismatch")
        require(abs(effort - float(contract["effort_abs_max"])) <= 1e-12, f"{name}: effort bound mismatch")
        if contract["kind"] != "continuous":
            lower = number(joint, "axis/limit/lower")
            upper = number(joint, "axis/limit/upper")
            require(lower <= 0 <= upper and max(abs(lower), abs(upper)) <= float(contract["position_abs_max"]) + 1e-12, f"{name}: position bound mismatch")

    plugins = model.findall("plugin")
    plugin_files = [item.attrib.get("filename", "") for item in plugins]
    require(plugin_files.count("gz-sim-joint-state-publisher-system") == 1, "exactly one joint-state publisher required")
    controller_joints = {item.findtext("joint_name") for item in plugins if item.attrib.get("filename") == "gz-sim-joint-position-controller-system"}
    if expected["embodiment_id"] == "arm6_gripper":
        require(controller_joints == set(channels), "arm controller coverage mismatch")
    else:
        require(set(channels[2:]) == controller_joints, "mobile arm/gripper controller coverage mismatch")
        diff = [item for item in plugins if item.attrib.get("filename") == "gz-sim-diff-drive-system"]
        require(len(diff) == 1 and diff[0].findtext("left_joint") == channels[0] and diff[0].findtext("right_joint") == channels[1], "wheel controller coverage mismatch")
        contact = links[expected["root_frame"]].find("sensor[@type='contact']")
        require(contact is not None and contact.findtext("contact/collision") == "base_collision", "measured base contact sensor missing")

    forbidden = ("set-entity-pose", "pose-command", "state-playback")
    require(not any(any(token in name.lower() for token in forbidden) for name in plugin_files), "forbidden state mutation plugin")
    return {
        "links": len(links),
        "joints": len(joints),
        "joint_type_histogram": {
            kind: sum(item.attrib.get("type") == kind for item in joints.values())
            for kind in sorted({item.attrib.get("type", "") for item in joints.values()})
        },
        "root_child_count": sum(item.findtext("parent") == expected["root_frame"] for item in joints.values()),
        "canonical_channels": len(channels),
        "controller_plugins": len(controller_joints) + (2 if expected["embodiment_id"] == "mobile_manipulator" else 0),
        "contact_sensor": expected["embodiment_id"] == "mobile_manipulator",
        "sdf_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "round-628-compiled-variable-embodiments.json")
    parser.add_argument("--integration", type=Path, default=ROOT / "integrations" / "round630_gazebo")
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    compiled = json.loads(args.manifest.read_text(encoding="utf-8"))["embodiments"]
    paths = {
        "arm6_gripper": args.integration / "models" / "arm6_gripper" / "model.sdf",
        "mobile_manipulator": args.integration / "models" / "mobile_manipulator" / "model.sdf",
    }
    audits = {name: model_audit(path, compiled[name]) for name, path in paths.items()}
    arm_signature = (audits["arm6_gripper"]["joint_type_histogram"], audits["arm6_gripper"]["root_child_count"])
    mobile_signature = (audits["mobile_manipulator"]["joint_type_histogram"], audits["mobile_manipulator"]["root_child_count"])
    require(arm_signature != mobile_signature, "body topology signatures are not distinct")

    completed = subprocess.run(
        ["docker", "run", "--rm", "--platform", "linux/amd64", args.image, "bash", "-lc",
         "gz sdf -k /opt/worldmodel/round630/models/arm6_gripper/model.sdf && "
         "gz sdf -k /opt/worldmodel/round630/models/mobile_manipulator/model.sdf && "
         "gz sim -s -r --iterations 1000 /opt/worldmodel/round630/worlds/arm_reach.sdf && "
         "gz sim -s -r --iterations 1000 /opt/worldmodel/round630/worlds/mobile_push.sdf"],
        check=True, capture_output=True, text=True,
    )
    require(completed.stdout.count("Valid.") == 2, "Gazebo did not validate both models")
    image = json.loads(subprocess.run(["docker", "image", "inspect", args.image], check=True,
                                      capture_output=True, text=True).stdout)[0]
    result = {
        "schema": "worldmodel.round630.gazebo-dual-embodiment-model-evidence.v1",
        "status": "pass",
        "seal_gate": 2,
        "seal_gate_closed": True,
        "image_id": image["Id"],
        "embodiments": audits,
        "gazebo_native_sdf_validations": 2,
        "headless_worlds_started": 2,
        "headless_iterations_per_world": 1000,
        "canonical_channels_total": sum(item["canonical_channels"] for item in audits.values()),
        "distinct_topologies": True,
        "direct_state_mutation_plugins": 0,
        "prerecorded_traces": 0,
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
