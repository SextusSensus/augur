#!/usr/bin/env python3
"""Audit the reproducible Round 630 Gazebo bootstrap without closing a seal gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def run(*command: str) -> str:
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    return completed.stdout


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    inspection = json.loads(run("docker", "image", "inspect", args.image))[0]
    inventory = run(
        "docker", "run", "--rm", "--platform", "linux/amd64", args.image,
        "bash", "-lc",
        "source /opt/ros/jazzy/setup.bash && gz sim --versions && "
        "dpkg-query -W -f='${Package}=${Version}\\n' | LC_ALL=C sort",
    ).splitlines()
    gazebo_version = inventory[0]
    packages = inventory[1:]
    package_map = dict(line.split("=", 1) for line in packages)
    expected = {
        "ros-jazzy-ros-gz-sim": "1.0.22-1noble.20260615.173223",
        "ros-jazzy-ros-gz-bridge": "1.0.22-1noble.20260615.142443",
        "ros-jazzy-ros-gz-interfaces": "1.0.22-1noble.20260615.112415",
    }
    if gazebo_version != "8.11.0":
        raise AssertionError(f"unexpected Gazebo version {gazebo_version}")
    if any(package_map.get(name) != version for name, version in expected.items()):
        raise AssertionError("pinned ROS/Gazebo package mismatch")

    validation = run(
        "docker", "run", "--rm", "--platform", "linux/amd64", args.image,
        "bash", "-lc",
        "gz sdf -k /opt/worldmodel/round630/models/arm6_gripper/model.sdf && "
        "gz sim -s -r --iterations 1000 /opt/worldmodel/round630/worlds/arm_reach.sdf",
    )
    if "Valid." not in validation:
        raise AssertionError("arm SDF validation did not report Valid")

    result = {
        "schema": "worldmodel.round630.gazebo-runtime-bootstrap.v1",
        "status": "pass",
        "seal_gate_closed": False,
        "image_id": inspection["Id"],
        "image_architecture": inspection["Architecture"],
        "image_os": inspection["Os"],
        "image_size_bytes": inspection["Size"],
        "gazebo_version": gazebo_version,
        "pinned_packages": expected,
        "transitive_package_count": len(packages),
        "transitive_package_manifest_sha256": hashlib.sha256(("\n".join(packages) + "\n").encode()).hexdigest(),
        "arm_sdf_valid": True,
        "headless_arm_world_iterations": 1000,
        "headless_arm_world_exit_status": 0,
        "remaining_gate_1": ["physics_backend_runtime_receipt", "loaded_system_inventory", "process_graph", "derived_image_rebuild_identity"],
        "remaining_gate_2": ["mobile_manipulator_model", "deep_dual_model_semantic_audit"],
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
