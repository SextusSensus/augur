#!/usr/bin/env python3
"""Gate-10 installed parity, focused replay, tamper, and regression seal."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_onboarding import inspect_onboarding_package  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError("JSON root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def refused(call: Callable[[], Any]) -> bool:
    try:
        call()
    except ContractValidationError:
        return True
    return False


def installed_inspection_digest(python_root: Path, package: Path) -> str:
    script = """import hashlib,json,sys
from pathlib import Path
from src.body_conditioned_onboarding import inspect_onboarding_package
value=inspect_onboarding_package(Path(sys.argv[1]))
print(hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(python_root)
    completed = subprocess.run([sys.executable, "-c", script, str(package)], cwd=python_root, env=env, capture_output=True, text=True, timeout=60)
    require(completed.returncode == 0, "installed inspection failed: " + completed.stderr)
    digest = completed.stdout.strip()
    require(len(digest) == 64, "installed inspection digest differs")
    return digest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round632_gate10_packaging_regression_contract.json")
    parser.add_argument("--build", type=Path, default=ROOT / "build-round632-gate10")
    parser.add_argument("--install", type=Path, default=ROOT / "install-round632")
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    contract = load(args.contract)
    require(contract["status"] == "frozen-before-execution" and contract["frozen_before_execution"] is True, "Gate-10 contract is not frozen")

    identities = contract["required_gate_evidence_identities"]
    require(len(identities) == contract["required_focused_gates"], "focused gate count differs")
    focused_checks = 0
    evidence_hashes = {}
    for gate, (name, identity) in enumerate(identities.items(), 1):
        path = ROOT / "data" / name
        evidence = load(path)
        require(evidence.get("seal_gate") == gate and evidence.get("seal_gate_closed") is True and evidence.get("status") == "pass", name + " is not closed")
        require(evidence.get("evidence_identity") == identity, name + " identity differs")
        require(evidence.get("actual_training_executed") is False and evidence.get("physical_execution_authorized") is False, name + " widened authority")
        focused_checks += int(evidence["checks_passed"])
        evidence_hashes[name] = sha(path)
    require(focused_checks == contract["required_focused_checks"], "focused check coverage differs")

    installed_python = args.install.resolve() / "share/worldmodel/python"
    source_hashes, installed_hashes = {}, {}
    for relative in contract["required_source_installed_files"]:
        source = ROOT / relative
        installed = installed_python / relative
        require(installed.is_file(), relative + " is not installed")
        source_hashes[relative] = sha(source)
        installed_hashes[relative] = sha(installed)
        require(source.read_bytes() == installed.read_bytes(), relative + " source/install bytes differ")
    cli_hashes = {}
    for name in contract["required_installed_clis"]:
        source = ROOT / name
        installed = args.install.resolve() / "bin" / name
        require(installed.is_file() and source.read_bytes() == installed.read_bytes(), name + " installed CLI differs")
        cli_hashes[name] = sha(installed)

    package = ROOT / "packages/round-632-arm-onboarding"
    source_digest = installed_inspection_digest(ROOT, package)
    installed_digest = installed_inspection_digest(installed_python, package)
    require(source_digest == installed_digest, "source/install functional inspection differs")

    focused_harnesses = [
        "632_transition_record_contract_harness.py",
        "632_company_mapping_harness.py",
        "632_portable_jsonl_ingestion_harness.py",
        "632_causal_split_continuity_harness.py",
        "632_analytic_target_materialization_harness.py",
        "632_graph_batch_collation_harness.py",
        "632_zero_step_loss_conformance_harness.py",
        "632_heldout_evaluation_boundary_harness.py",
        "632_no_code_onboarding_harness.py",
    ]
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round632-gate10-") as raw:
        temporary = Path(raw)
        replay_results = {}
        for name in focused_harnesses:
            output = temporary / (name + ".json")
            completed = subprocess.run([sys.executable, str(ROOT / "experiments" / name), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=120)
            require(completed.returncode == 0, name + " replay failed: " + completed.stderr)
            replay = load(output)
            require(replay.get("status") == "pass" and replay.get("evidence_identity") == identities[list(identities)[focused_harnesses.index(name)]], name + " replay identity differs")
            replay_results[name] = replay["checks_passed"]

        tampered = temporary / "tampered-onboarding"
        shutil.copytree(package, tampered)
        (tampered / "dataset" / "records.jsonl").write_bytes(b"tampered\n")
        package_tamper_refused = refused(lambda: inspect_onboarding_package(tampered))

        installed_example_root = args.install.resolve() / "share/worldmodel/examples"
        installed_output = installed_python / ("round632-installed-cli-" + next(tempfile._get_candidate_names()))
        env = dict(os.environ)
        env["PYTHONPATH"] = str(installed_python)
        try:
            completed = subprocess.run(
                [sys.executable, str(args.install.resolve() / "bin/prepare_body_conditioned_onboarding.py"), "--config", str(installed_example_root / "round632_onboarding/arm.json"), "--output", str(installed_output), "--dry-run"],
                cwd=installed_example_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            require(completed.returncode == 0, "installed no-code CLI failed: " + completed.stderr)
            installed_cli_result = json.loads(completed.stdout)
            require(installed_cli_result["onboarding_id"] == inspect_onboarding_package(package)["onboarding_id"], "installed no-code CLI identity differs")
        finally:
            if installed_output.exists():
                shutil.rmtree(installed_output)

    predecessor = contract["required_predecessor"]
    previous = load(ROOT / "data" / predecessor["file"])
    require(previous.get("status") == "pass" and previous.get("seal_gate_closed") is True and previous.get("evidence_identity") == predecessor["evidence_identity"], "Round 631 predecessor differs")

    compile_paths = [ROOT / "src", ROOT / "prepare_body_conditioned_onboarding.py"] + [ROOT / "experiments" / name for name in focused_harnesses]
    compile_result = subprocess.run([sys.executable, "-m", "compileall", "-q", *map(str, compile_paths)], capture_output=True, text=True, timeout=120)
    strict_build = subprocess.run(["cmake", "--build", str(args.build), "--config", "Release", "--parallel", "8", "--", "/warnaserror"], capture_output=True, text=True, timeout=300)
    require(compile_result.returncode == 0, "Python strict compilation failed")
    require(strict_build.returncode == 0, "incremental strict build failed")

    suite = ET.parse(args.junit).getroot()
    tests = int(suite.attrib.get("tests", 0))
    failures = int(suite.attrib.get("failures", 0))
    errors = int(suite.attrib.get("errors", 0))
    skipped = int(suite.attrib.get("skipped", 0))
    duration = float(suite.attrib.get("time", 0.0))
    require(tests == contract["required_complete_registered_tests"] and failures == errors == skipped == 0, "complete regression differs")

    result = {
        "schema": "worldmodel.round632.packaging-regression-seal-evidence.v1",
        "status": "pass",
        "seal_gate": 10,
        "seal_gate_closed": True,
        "contract_sha256": sha(args.contract),
        "authoritative_gate_evidence_files": len(evidence_hashes),
        "authoritative_focused_checks_passed": focused_checks,
        "authoritative_evidence_file_sha256": evidence_hashes,
        "focused_harness_replay_checks": replay_results,
        "installed_parity_files": len(source_hashes),
        "installed_cli_parity_files": len(cli_hashes),
        "source_file_sha256": source_hashes,
        "installed_file_sha256": installed_hashes,
        "installed_cli_sha256": cli_hashes,
        "source_functional_sha256": source_digest,
        "installed_functional_sha256": installed_digest,
        "installed_no_code_cli_passed": True,
        "package_tamper_refused": package_tamper_refused,
        "python_strict_compile_passed": True,
        "strict_native_build_passed": True,
        "predecessor_round": 631,
        "predecessor_evidence_identity": previous["evidence_identity"],
        "registered_tests_passed": tests,
        "registered_tests_total": tests,
        "registered_test_duration_seconds": duration,
        "actual_training_executed": False,
        "dataset_rows_consumed_for_training": 0,
        "optimizer_steps": 0,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
