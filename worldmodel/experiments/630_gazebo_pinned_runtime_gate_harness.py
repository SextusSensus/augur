#!/usr/bin/env python3
"""Gate-1 runtime, package, backend, system, graph, and rebuild audit."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, capture_output=True, **kwargs)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def inspect(image: str) -> dict[str, Any]:
    return json.loads(run(["docker", "image", "inspect", image]).stdout)[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--context", type=Path, default=ROOT / "integrations" / "round630_gazebo")
    parser.add_argument("--round629-context", type=Path, default=ROOT / "integrations" / "round629_ros2_ws" / "src")
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "round-630-gazebo-pinned-runtime-raw")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    before = inspect(args.image)
    run(["docker", "build", "--platform", "linux/amd64", "--build-context",
         f"round629={args.round629_context}", "-t", args.image, str(args.context)])
    after = inspect(args.image)
    require(before["Id"] == after["Id"], "derived image rebuild changed identity")
    require(after["Architecture"] == "amd64" and after["Os"] == "linux", "wrong image platform")

    args.raw.mkdir(parents=True, exist_ok=True)
    mount = f"{args.raw.resolve()}:/evidence"
    run(["docker", "run", "--rm", "--platform", "linux/amd64", "-v", mount, args.image,
         "bash", "-lc", "/opt/worldmodel/round630/scripts/run_runtime_probe.sh /evidence"])

    inventory = (args.raw / "runtime_inventory.txt").read_text(encoding="utf-8").splitlines()
    require(inventory[0] == "ROS_DISTRO=jazzy" and inventory[1] == "8.11.0", "runtime distribution/version mismatch")
    package_lines = [line for line in inventory if "=" in line and not line.startswith("ROS_DISTRO=")]
    packages = dict(line.split("=", 1) for line in package_lines)
    expected = {
        "ros-jazzy-ros-gz-sim": "1.0.22-1noble.20260615.173223",
        "ros-jazzy-ros-gz-bridge": "1.0.22-1noble.20260615.142443",
        "ros-jazzy-ros-gz-interfaces": "1.0.22-1noble.20260615.112415",
    }
    require(all(packages.get(key) == value for key, value in expected.items()), "pinned package mismatch")

    worlds: dict[str, Any] = {}
    for world, required_systems, required_topics in (
        ("arm_reach", {"Physics", "UserCommands", "SceneBroadcaster", "JointStatePublisher", "JointPositionController"},
         {"/world/arm_reach/model/arm6_gripper/joint_state", "/worldmodel/arm/shoulder_pan/cmd_pos"}),
        ("mobile_push", {"Physics", "UserCommands", "SceneBroadcaster", "Contact", "JointStatePublisher", "DiffDrive", "JointPositionController"},
         {"/world/mobile_push/model/mobile_manipulator/joint_state", "/worldmodel/mobile/cmd_vel",
          "/world/mobile_push/model/mobile_manipulator/link/mobile_base/sensor/front_contact/contact"}),
    ):
        log = ANSI.sub("", (args.raw / f"{world}_server.log").read_text(encoding="utf-8"))
        systems = set(re.findall(r"Loaded system \[gz::sim::systems::([^\]]+)\]", log))
        topics = set((args.raw / f"{world}_topics.txt").read_text(encoding="utf-8").splitlines())
        services = set((args.raw / f"{world}_services.txt").read_text(encoding="utf-8").splitlines())
        processes = (args.raw / f"{world}_processes.txt").read_text(encoding="utf-8")
        post_cleanup = (args.raw / f"{world}_post_cleanup_processes.txt").read_text(encoding="utf-8")
        require("gz::physics::dartsim::Plugin" in log, f"{world}: DART backend not observed")
        require(required_systems <= systems, f"{world}: loaded systems incomplete: {required_systems - systems}")
        require(required_topics <= topics, f"{world}: runtime topics incomplete: {required_topics - topics}")
        require(f"/world/{world}/control" in services and f"/world/{world}/state" in services, f"{world}: services incomplete")
        require(f"{world}.sdf" in processes and "gz sim -s -r" in processes, f"{world}: independent server process absent")
        require(f"{world}.sdf" not in post_cleanup, f"{world}: server survived bounded process-group cleanup")
        worlds[world] = {
            "physics_backend": "gz::physics::dartsim::Plugin",
            "loaded_systems": sorted(systems),
            "services": len(services),
            "topics": len(topics),
            "required_topics_present": sorted(required_topics),
            "server_process_observed": True,
            "server_process_group_cleanup_verified": True,
        }

    raw_files = sorted(args.raw.glob("*"))
    raw_hash = hashlib.sha256(b"".join(path.name.encode() + b"\0" + path.read_bytes() for path in raw_files)).hexdigest()
    result = {
        "schema": "worldmodel.round630.gazebo-pinned-runtime-evidence.v1",
        "status": "pass",
        "seal_gate": 1,
        "seal_gate_closed": True,
        "image_id": after["Id"],
        "image_size_bytes": after["Size"],
        "rebuild_identity_stable": True,
        "gazebo_version": "8.11.0",
        "ros_distribution": "jazzy",
        "pinned_packages": expected,
        "transitive_package_count": len(package_lines),
        "transitive_package_manifest_sha256": hashlib.sha256(("\n".join(package_lines) + "\n").encode()).hexdigest(),
        "worlds": worlds,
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
