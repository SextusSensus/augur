#!/usr/bin/env python3
"""Independent final-gate audit for the pinned Round 629 ROS 2 bridge."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"{path}: top-level value must be an object")
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    evidence_names = [
        "round-629-ros2-interface-semantic-validation.json",
        "round-629-ros2-live-graph-evidence.json",
        "round-629-ros2-two-embodiment-conformance.json",
        "round-629-ros2-shadow-nondispatch.json",
        "round-629-ros2-qos-timing.json",
        "round-629-ros2-live-semantic-fault-matrix.json",
        "round-629-ros2-process-fault-watchdog.json",
        "round-629-ros2-restart-domain-isolation.json",
        "round-629-ros2-transport-transformations.json",
    ]
    evidence: dict[str, dict[str, Any]] = {}
    for name in evidence_names:
        value = read_json(args.data / name)
        require(value.get("status") == "pass", f"{name}: status is not pass")
        require(value.get("physical_execution_authorized") is False, f"{name}: physical authority must be false")
        gates = value.get("gates", {})
        require(isinstance(gates, dict), f"{name}: gates must be an object")
        require(all(item is True for item in gates.values()), f"{name}: at least one evidence gate is not true")
        evidence[name] = value

    semantic = args.data / "round-629-ros2-interface-semantic-validation.json"
    semantic_installed = args.data / "round-629-ros2-interface-semantic-validation-installed.json"
    conformance = args.data / "round-629-ros2-two-embodiment-conformance.json"
    conformance_installed = args.data / "round-629-ros2-two-embodiment-conformance-installed.json"
    require(semantic.read_bytes() == semantic_installed.read_bytes(), "installed semantic evidence differs byte-for-byte")
    require(conformance.read_bytes() == conformance_installed.read_bytes(), "installed conformance evidence differs byte-for-byte")

    round624 = read_json(args.data / "round-624-predecessor-audit-round629.json")
    require(round624.get("status") == "pass", "Round 624 predecessor audit did not pass")
    require(round624.get("focused_gate_groups_passed") == 8, "Round 624 predecessor gate coverage is incomplete")
    require(round624.get("claim_boundary", {}).get("physical_hardware") is False, "Round 624 claim boundary widened")

    round628 = read_json(args.data / "round-628-predecessor-audit-round629.json")
    require(round628.get("status") == "pass", "Round 628 predecessor audit did not pass")
    require(round628.get("tests_passed") == 6 and round628.get("tests_total") == 6, "Round 628 focused suite is incomplete")
    require(round628.get("physical_execution_authorized") is False, "Round 628 predecessor receipt widened authority")

    progress = read_json(args.data / "round-629-pinned-ros2-dds-typed-lifecycle-bridge-progress.json")
    require(progress.get("round") == 629, "wrong round progress supplied")
    seal_state = (progress.get("status"), progress.get("seal_gates_passed"))
    require(
        progress.get("seal_gates_total") == 10
        and seal_state in {("active", 9), ("sealed", 10)},
        "seal harness requires the gate-10 transition or sealed state",
    )
    require(progress.get("physical_execution_authorized") is False, "Round 629 progress widened authority")

    result = {
        "schema": "worldmodel.round629.pinned-ros2-dds-seal-evidence.v1",
        "status": "pass",
        "authoritative_evidence_files": len(evidence_names),
        "authoritative_evidence_statuses_pass": len(evidence_names),
        "authoritative_evidence_gates_pass": sum(len(value.get("gates", {})) for value in evidence.values()),
        "installed_semantic_byte_identical": True,
        "installed_conformance_byte_identical": True,
        "semantic_sha256": sha256(semantic),
        "conformance_sha256": sha256(conformance),
        "round624_predecessor_gate_groups_passed": 8,
        "round628_predecessor_tests_passed": 6,
        "round628_predecessor_tests_total": 6,
        "seal_gate": 10,
        "physical_execution_authorized": False,
    }
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
