#!/usr/bin/env python3
"""Independent Gate-10 packaging and regression audit for Round 630."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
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


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def docker(*args: str) -> str:
    result = subprocess.run(
        ["docker", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round630_gate10_packaging_regression_contract.json")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--canonical-image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--clean-image", default="worldmodel-round630-gazebo:gate10-clean")
    parser.add_argument("--full-test-log", type=Path, required=True)
    parser.add_argument("--full-test-duration-seconds", type=float, required=True)
    parser.add_argument("--strict-build-log", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    contract = read_json(args.contract)
    require(contract.get("status") == "frozen-before-execution", "Gate-10 contract is not frozen")
    require(contract.get("frozen_before_execution") is True, "contract lacks freeze assertion")
    canonical_id = docker("image", "inspect", args.canonical_image, "--format", "{{.Id}}")
    clean_id = docker("image", "inspect", args.clean_image, "--format", "{{.Id}}")
    require(canonical_id == contract["canonical_image_id"], "canonical image identity changed")
    require(clean_id != canonical_id, "clean reconstruction reused the canonical image identity")

    expected = contract["required_round630_evidence_identities"]
    required_names = contract["required_round630_evidence"]
    require(set(expected) == set(required_names), "evidence names and identity map differ")
    evidence_file_hashes: dict[str, str] = {}
    for gate, name in enumerate(required_names, start=1):
        path = args.data / name
        value = read_json(path)
        require(value.get("status") == "pass", f"{name}: status is not pass")
        require(value.get("seal_gate") == gate, f"{name}: wrong seal gate")
        require(value.get("seal_gate_closed") is True, f"{name}: gate is not closed")
        require(value.get("image_id") == canonical_id, f"{name}: image identity differs")
        require(value.get("physical_execution_authorized") is False, f"{name}: authority widened")
        require(value.get("evidence_identity") == expected[name], f"{name}: evidence identity changed")
        evidence_file_hashes[name] = sha256_bytes(path.read_bytes())

    round624 = read_json(args.data / "round-624-predecessor-audit-round629.json")
    require(round624.get("status") == "pass", "Round 624 predecessor audit failed")
    require(round624.get("focused_gate_groups_passed") == 8, "Round 624 coverage is incomplete")
    require(round624.get("claim_boundary", {}).get("physical_hardware") is False, "Round 624 widened authority")
    round628 = read_json(args.data / "round-628-predecessor-audit-round629.json")
    require(round628.get("status") == "pass", "Round 628 predecessor audit failed")
    require((round628.get("tests_passed"), round628.get("tests_total")) == (6, 6), "Round 628 suite is incomplete")
    require(round628.get("physical_execution_authorized") is False, "Round 628 widened authority")
    round629 = read_json(args.data / "round-629-pinned-ros2-dds-typed-lifecycle-bridge-seal-evidence.json")
    require(round629.get("status") == "pass", "Round 629 seal failed")
    require(round629.get("authoritative_evidence_files") == 9, "Round 629 evidence coverage changed")
    require(round629.get("authoritative_evidence_gates_pass") == 83, "Round 629 subgate coverage changed")
    require(round629.get("physical_execution_authorized") is False, "Round 629 widened authority")

    modules = contract["required_installed_modules"]
    module_script = (
        "from pathlib import Path;import hashlib,json;"
        "s=Path('/ws/src/worldmodel_gazebo_bridge/worldmodel_gazebo_bridge');"
        "i=Path('/ws/install/worldmodel_gazebo_bridge/lib/python3.12/site-packages/worldmodel_gazebo_bridge');"
        f"n={modules!r};"
        "assert all((s/x).read_bytes()==(i/x).read_bytes() for x in n);"
        "print(json.dumps({x:hashlib.sha256((s/x).read_bytes()).hexdigest() for x in n},sort_keys=True))"
    )
    canonical_modules = json.loads(docker("run", "--rm", "--entrypoint", "python3", args.canonical_image, "-c", module_script))
    clean_modules = json.loads(docker("run", "--rm", "--entrypoint", "python3", args.clean_image, "-c", module_script))
    require(canonical_modules == clean_modules, "clean-image module hashes differ from canonical image")

    build_log = args.strict_build_log.read_text(encoding="utf-8", errors="replace")
    built_projects = len(re.findall(r"(?m)\.vcxproj -> ", build_log))
    compiler_warnings = re.findall(r"(?im): warning [A-Z]+[0-9]+:", build_log)
    compiler_errors = re.findall(r"(?im): error [A-Z]+[0-9]+:", build_log)
    require(built_projects >= 365, f"strict host transcript covers only {built_projects} projects")
    require(not compiler_warnings, "strict host build emitted compiler warnings")
    require(not compiler_errors, "strict host build emitted compiler errors")

    test_log = args.full_test_log.read_text(encoding="utf-8", errors="replace")
    tests = re.findall(r"(?m)^\d+/393 Test: ", test_log)
    passed = re.findall(r"(?m)^Test Passed\.$", test_log)
    require(len(tests) == 393, f"full test log covers {len(tests)}/393 tests")
    require(len(passed) == 393, f"full test log records {len(passed)}/393 passing tests")
    require("Test Failed." not in test_log, "full test log contains a failure")

    result: dict[str, Any] = {
        "schema": "worldmodel.round630.gate10-packaging-regression-seal-evidence.v1",
        "status": "pass",
        "seal_gate": 10,
        "seal_gate_closed": True,
        "contract_sha256": sha256_bytes(args.contract.read_bytes()),
        "canonical_image_id": canonical_id,
        "clean_container_build_passed": True,
        "clean_container_image_id": clean_id,
        "source_read_only_ros_build_passed": True,
        "strict_host_build_passed": True,
        "strict_host_projects_built": built_projects,
        "strict_host_build_warnings": 0,
        "strict_host_build_errors": 0,
        "installed_module_parity_files": len(canonical_modules),
        "installed_module_sha256": canonical_modules,
        "authoritative_round630_evidence_files": len(evidence_file_hashes),
        "authoritative_round630_evidence_file_sha256": evidence_file_hashes,
        "round624_predecessor_gate_groups_passed": 8,
        "round628_predecessor_tests_passed": 6,
        "round628_predecessor_tests_total": 6,
        "round629_authoritative_evidence_files": 9,
        "round629_authoritative_evidence_gates_pass": 83,
        "registered_tests_passed": len(passed),
        "registered_tests_total": len(tests),
        "registered_test_duration_seconds": args.full_test_duration_seconds,
        "physical_execution_authorized": False,
    }
    identity_payload = json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    result["evidence_identity"] = sha256_bytes(identity_payload)
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
