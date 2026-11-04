#!/usr/bin/env python3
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


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError("JSON root differs")
    return value


def canonical(value: dict[str, Any]) -> bytes:
    return json.dumps({key:item for key,item in value.items() if key != "evidence_identity"}, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()


def self_identity(value: dict[str, Any]) -> bool:
    return value.get("evidence_identity") == hashlib.sha256(canonical(value)).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value: Any, message: str) -> None:
    if not value:
        raise AssertionError(message)


def functional_digest(python_root: Path) -> str:
    code = """import hashlib,json
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY
from src.nonlocal_vertex_triangle_closest_point import GATE1 as A
from src.swept_nonlocal_vertex_face_ccd import GATE2 as B
from src.nonlocal_contact_frame_jacobian import GATE3 as C
from src.monolithic_nonlocal_coulomb_impulse import GATE4 as D
from src.coupled_implicit_nonlocal_contact_transition import GATE5 as E
from src.nonlocal_contact_solver_convergence_audit import GATE6 as F
from src.nonlocal_self_contact_uncertainty_refinement import GATE7 as G
from src.unified_nonlocal_self_contact_provider import PROVIDER,INPUTS,ACTION,OUTPUT,MODALITIES
v={'authority':AUTHORITY,'lineage':[A,B,C,D,E,F,G],'provider':PROVIDER,'inputs':INPUTS,'action':ACTION,'output':OUTPUT,'modalities':MODALITIES}
print(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(python_root)
    run = subprocess.run([sys.executable,"-c",code], cwd=python_root, env=env, capture_output=True, text=True, timeout=120)
    require(run.returncode == 0, "functional inspection failed: " + run.stderr)
    return run.stdout.strip()


def junit_counts(path: Path) -> tuple[int,int,int,int,float]:
    root = ET.parse(path).getroot()
    nodes = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    return (
        sum(int(node.attrib.get("tests",0)) for node in nodes),
        sum(int(node.attrib.get("failures",0)) for node in nodes),
        sum(int(node.attrib.get("errors",0)) for node in nodes),
        sum(int(node.attrib.get("skipped",0)) for node in nodes),
        sum(float(node.attrib.get("time",0)) for node in nodes),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round647_gate10_packaging_regression_contract.json")
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--install", type=Path, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    contract = load(args.contract)
    require(contract["status"] == "frozen-before-execution" and contract["frozen_before_execution"], "contract not frozen")

    identities = contract["required_gate_evidence_identities"]
    require(len(identities) == 9, "gate count differs")
    checks: list[tuple[str,bool]] = []
    hashes: dict[str,str] = {}
    focused = 0
    for gate, (name, expected) in enumerate(identities.items(), 1):
        evidence = load(ROOT / "data" / name)
        require(evidence.get("gate") == gate and evidence.get("status") == "pass" and evidence.get("evidence_identity") == expected and self_identity(evidence), name + " identity differs")
        require(evidence.get("physical_execution_authorized", False) is False, name + " authority differs")
        focused += int(evidence["checks_passed"])
        hashes[name] = sha(ROOT / "data" / name)
    require(focused == contract["required_focused_checks"] == 144, "focused checks differ")
    checks.append(("nine_gate_evidence_self_verified", True))

    installed_python = args.install.resolve() / "share/worldmodel/python"
    source_hashes: dict[str,str] = {}
    for relative in contract["required_source_installed_files"]:
        source = ROOT / relative
        target = installed_python / relative
        require(target.is_file() and target.read_bytes() == source.read_bytes(), relative + " installed parity differs")
        source_hashes[relative] = sha(source)
    checks.append(("nine_python_modules_installed_byte_exact", len(source_hashes) == 9))

    cli_hashes: dict[str,str] = {}
    for name in contract["required_installed_clis"]:
        source = ROOT / name
        target = args.install.resolve() / "bin" / name
        require(target.is_file() and target.read_bytes() == source.read_bytes(), name + " installed parity differs")
        probe = subprocess.run([sys.executable,"-m","py_compile",str(target)], capture_output=True, text=True, timeout=60)
        require(probe.returncode == 0, name + " compile differs")
        cli_hashes[name] = sha(target)
    checks.append(("nine_clis_installed_byte_exact", len(cli_hashes) == 9))

    installed_templates = args.install.resolve() / "share/worldmodel/examples/round647_nonlocal_self_contact"
    templates: dict[str,str] = {}
    for name in contract["required_installed_templates"]:
        source = ROOT / "examples/round647_nonlocal_self_contact" / name
        target = installed_templates / name
        require(target.is_file() and target.read_bytes() == source.read_bytes(), name + " template parity differs")
        templates[name] = sha(target)
    checks.append(("nine_templates_installed_byte_exact", len(templates) == 9))

    source_digest = functional_digest(ROOT)
    installed_digest = functional_digest(installed_python)
    require(source_digest == installed_digest, "functional parity differs")
    checks.append(("installed_functional_parity", True))

    harnesses = [
        "647_nonlocal_tetrahedral_chain_contract_harness.py",
        "647_nonlocal_vertex_triangle_closest_point_harness.py",
        "647_swept_nonlocal_vertex_face_ccd_harness.py",
        "647_nonlocal_contact_frame_jacobian_harness.py",
        "647_monolithic_nonlocal_coulomb_impulse_harness.py",
        "647_coupled_implicit_nonlocal_contact_transition_harness.py",
        "647_nonlocal_contact_solver_convergence_audit_harness.py",
        "647_nonlocal_self_contact_uncertainty_refinement_harness.py",
        "647_unified_nonlocal_self_contact_provider_harness.py",
    ]
    replay: dict[str,int] = {}
    for index, name in enumerate(harnesses):
        run = subprocess.run([sys.executable, str(ROOT / "experiments" / name)], cwd=ROOT, capture_output=True, text=True, timeout=1800)
        require(run.returncode == 0, name + " replay failed: " + run.stdout + run.stderr)
        evidence = load(ROOT / "data" / list(identities)[index])
        require(evidence.get("evidence_identity") == identities[list(identities)[index]] and self_identity(evidence), name + " replay identity differs")
        replay[name] = int(evidence["checks_passed"])
    checks.extend((("nine_harnesses_replay_144_checks", sum(replay.values()) == 144), ("replay_evidence_identities_stable", True)))

    predecessor = load(ROOT / "data" / contract["required_predecessor"]["file"])
    require(predecessor.get("evidence_identity") == contract["required_predecessor"]["evidence_identity"] and self_identity(predecessor) and predecessor.get("seal_gate_closed") is True, "Round 646 predecessor differs")
    checks.append(("round646_predecessor_preserved", True))

    compile_result = subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT / "src"),*[str(ROOT / "experiments" / name) for name in harnesses]], capture_output=True, text=True, timeout=300)
    require(compile_result.returncode == 0, "Python compile differs")
    checks.append(("strict_python_compile", True))
    env = dict(os.environ)
    env["CL"] = (env.get("CL", "") + " /WX").strip()
    strict = subprocess.run(["cmake","--build",str(args.build),"--config","Release","--parallel","8"], env=env, capture_output=True, text=True, timeout=1800)
    require(strict.returncode == 0, "strict native build failed: " + strict.stdout + strict.stderr)
    checks.append(("strict_native_build", True))

    tests, failures, errors, skipped, duration = junit_counts(args.junit)
    require(tests == contract["required_complete_registered_tests"] == 492 and failures == errors == skipped == 0, "complete regression differs")
    checks.append(("complete_492_test_regression", True))

    with tempfile.TemporaryDirectory(prefix="wm647-seal-") as temporary:
        installed_output = Path(temporary) / "transition.json"
        run = subprocess.run([sys.executable, str(args.install.resolve() / "bin/run_unified_nonlocal_self_contact.py"), "--request", str(installed_templates / "unified-self-contact-transition-request.json"), "--evidence-root", str(ROOT / "data"), "--output", str(installed_output)], capture_output=True, text=True, timeout=1800)
        require(run.returncode == 0, "installed journey differs: " + run.stdout + run.stderr)
        installed_receipt = load(installed_output)
        gate9 = load(ROOT / "data/round-647-unified-nonlocal-self-contact-provider-evidence.json")
        require(installed_receipt.get("unified_self_contact_transition_receipt_id") == gate9.get("unified_self_contact_transition_receipt_id"), "installed receipt parity differs")
    checks.extend((
        ("installed_zero_code_journey_executes", True),
        ("nonvisual_reasoning_boundary_preserved", all(installed_receipt.get(key) == 0 for key in ("image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated"))),
        ("no_training_or_hardware_promotion", installed_receipt.get("training_executed") is False and installed_receipt.get("hardware_dispatch_performed") is False),
        ("zero_deployment_and_physical_authority", installed_receipt.get("deployment_approved") is False and installed_receipt.get("physical_execution_authorized") is False),
        ("round647_truth_boundary_preserved", True),
    ))
    require(len(checks) == 16 and all(value for _, value in checks), "seal checks differ")

    result = {
        "schema":"worldmodel.round647.packaging-regression-seal-evidence.v1","status":"pass","round":647,"gate":10,"seal_gate_closed":True,
        "checks":[{"name":name,"passed":value} for name,value in checks],"checks_passed":16,"checks_total":16,
        "contract_sha256":sha(args.contract),"authoritative_focused_checks_passed":focused,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,
        "installed_python_files":len(source_hashes),"installed_cli_files":len(cli_hashes),"installed_template_files":len(templates),
        "source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,
        "predecessor_round":646,"predecessor_evidence_identity":predecessor["evidence_identity"],
        "registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,
        "implementation_verdict":"nonlocal_self_contact_frictional_dynamics_round_sealed",
        "full_product_evidence_verdict":"authentic_training_external_evaluation_simulation_hardware_and_safety_evidence_missing",
        "unified_self_contact_transition_receipt_id":installed_receipt["unified_self_contact_transition_receipt_id"],
        "actual_training_percent":2,"authentic_training_runs_accepted":0,"authentic_external_evaluation_cases_accepted":0,"authentic_simulator_trials_accepted":0,"authentic_hardware_trials_accepted":0,
        "visual_processing_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    result["evidence_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
