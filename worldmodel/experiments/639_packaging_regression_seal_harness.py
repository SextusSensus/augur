#!/usr/bin/env python3
"""Gate-10 Round 639 focused replay, installed parity, predecessor, and regression seal."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise AssertionError("JSON root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value: Any, message: str) -> None:
    if not value:
        raise AssertionError(message)


def evidence_identity(value: dict[str, Any]) -> str:
    payload = {key: item for key, item in value.items() if key != "evidence_identity"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def functional_digest(python_root: Path) -> str:
    code = """import hashlib,json,sys
from pathlib import Path
from src.body_conditioned_revision_no_code_workflow import inspect_revision_workflow
v=inspect_revision_workflow(Path(sys.argv[1]));print(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
    package = ROOT / "packages/round-639-revision-no-code-workflow"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(python_root)
    result = subprocess.run(
        [sys.executable, "-c", code, str(package)], cwd=python_root, env=env,
        capture_output=True, text=True, timeout=300,
    )
    require(result.returncode == 0, "functional inspection failed: " + result.stderr)
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round639_gate10_packaging_regression_contract.json")
    parser.add_argument("--build", type=Path, default=ROOT / "build-round639-gate10")
    parser.add_argument("--install", type=Path, default=ROOT / "install-round639")
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    contract = load(args.contract)
    require(contract["status"] == "frozen-before-execution" and contract["frozen_before_execution"], "contract not frozen")

    identities = contract["required_gate_evidence_identities"]
    require(len(identities) == contract["required_focused_gates"], "gate count differs")
    checks = 0
    hashes: dict[str, str] = {}
    for gate, (name, identity) in enumerate(identities.items(), 1):
        path = ROOT / "data" / name
        evidence = load(path)
        require(evidence.get("seal_gate") == gate and evidence.get("seal_gate_closed") is True and evidence.get("status") == "pass", name + " not closed")
        require(evidence.get("evidence_identity") == identity and evidence_identity(evidence) == identity, name + " identity differs")
        require(evidence.get("physical_execution_authorized") is False and evidence.get("hardware_dispatch_performed") is False, name + " physical authority differs")
        require(evidence.get("actual_training_executed") is False and evidence.get("deployment_approved") is False, name + " training/deployment authority differs")
        checks += int(evidence["checks_passed"])
        hashes[name] = sha(path)
    require(checks == contract["required_focused_checks"], "focused checks differ")

    installed = args.install.resolve() / "share/worldmodel/python"
    source_hashes: dict[str, str] = {}
    installed_hashes: dict[str, str] = {}
    for relative in contract["required_source_installed_files"]:
        source = ROOT / relative
        target = installed / relative
        require(target.is_file(), relative + " absent from install")
        require(source.read_bytes() == target.read_bytes(), relative + " parity differs")
        source_hashes[relative] = sha(source)
        installed_hashes[relative] = sha(target)

    cli_hashes: dict[str, str] = {}
    for name in contract["required_installed_clis"]:
        source = ROOT / name
        target = args.install.resolve() / "bin" / name
        require(target.is_file() and source.read_bytes() == target.read_bytes(), name + " CLI parity differs")
        probe = subprocess.run([sys.executable, "-m", "py_compile", str(target)], capture_output=True, text=True, timeout=60)
        require(probe.returncode == 0, name + " installed CLI compile differs")
        cli_hashes[name] = sha(target)

    source_digest = functional_digest(ROOT)
    installed_digest = functional_digest(installed)
    require(source_digest == installed_digest, "installed functional behavior differs")
    harnesses = [
        "639_failure_directed_revision_objective_harness.py",
        "639_revision_trajectory_batch_harness.py",
        "639_revision_reference_loss_harness.py",
        "639_revision_horizon_drift_audit_harness.py",
        "639_revision_proper_uncertainty_audit_harness.py",
        "639_revision_selective_risk_audit_harness.py",
        "639_revision_counterfactual_preservation_harness.py",
        "639_revision_backend_adapter_harness.py",
        "639_revision_no_code_workflow_harness.py",
    ]
    replay: dict[str, int] = {}
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round639-gate10-") as directory:
        for index, name in enumerate(harnesses):
            output = Path(directory) / (name + ".json")
            result = subprocess.run([sys.executable, str(ROOT / "experiments" / name), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=900)
            require(result.returncode == 0, name + " replay failed: " + result.stdout + result.stderr)
            evidence = load(output)
            require(evidence.get("evidence_identity") == identities[list(identities)[index]], name + " replay identity differs")
            replay[name] = int(evidence["checks_passed"])

    predecessor = load(ROOT / "data" / contract["required_predecessor"]["file"])
    require(predecessor.get("evidence_identity") == contract["required_predecessor"]["evidence_identity"] and evidence_identity(predecessor) == predecessor["evidence_identity"] and predecessor.get("seal_gate_closed") is True, "predecessor differs")
    compile_result = subprocess.run([sys.executable, "-m", "compileall", "-q", str(ROOT / "src"), *[str(ROOT / "experiments" / name) for name in harnesses]], capture_output=True, text=True, timeout=180)
    require(compile_result.returncode == 0, "Python compile failed")
    strict_env = dict(os.environ)
    strict_env["CL"] = (strict_env.get("CL", "") + " /WX").strip()
    strict = subprocess.run(["cmake", "--build", str(args.build), "--config", "Release", "--parallel", "8"], env=strict_env, capture_output=True, text=True, timeout=1200)
    require(strict.returncode == 0, "strict build failed: " + strict.stdout + strict.stderr)

    suite = ET.parse(args.junit).getroot()
    tests = int(suite.attrib.get("tests", 0))
    failures = int(suite.attrib.get("failures", 0))
    errors = int(suite.attrib.get("errors", 0))
    skipped = int(suite.attrib.get("skipped", 0))
    duration = float(suite.attrib.get("time", 0))
    require(tests == contract["required_complete_registered_tests"] and failures == errors == skipped == 0, "complete regression differs")
    result = {
        "schema": "worldmodel.round639.packaging-regression-seal-evidence.v1",
        "status": "pass", "seal_gate": 10, "seal_gate_closed": True,
        "contract_sha256": sha(args.contract),
        "authoritative_gate_evidence_files": len(hashes),
        "authoritative_focused_checks_passed": checks,
        "authoritative_evidence_file_sha256": hashes,
        "focused_harness_replay_checks": replay,
        "installed_parity_files": len(source_hashes),
        "installed_cli_parity_files": len(cli_hashes),
        "installed_cli_behavior_verified": True,
        "source_file_sha256": source_hashes, "installed_file_sha256": installed_hashes,
        "installed_cli_sha256": cli_hashes,
        "source_functional_sha256": source_digest, "installed_functional_sha256": installed_digest,
        "python_strict_compile_passed": True, "strict_native_build_passed": True,
        "predecessor_round": 638, "predecessor_evidence_identity": predecessor["evidence_identity"],
        "registered_tests_passed": tests, "registered_tests_total": tests,
        "registered_test_duration_seconds": duration,
        "fixture_verdict": "revision_infrastructure_ready_for_external_training",
        "actual_external_evaluation_performed": False, "actual_training_executed": False,
        "dataset_rows_consumed_for_training": 0, "optimizer_steps": 0,
        "actual_physical_trials_performed": False, "hardware_measurements_performed": False,
        "hardware_dispatch_performed": False, "deployment_approved": False,
        "actuation_authorized": False, "physical_execution_authorized": False,
    }
    result["evidence_identity"] = evidence_identity(result)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
