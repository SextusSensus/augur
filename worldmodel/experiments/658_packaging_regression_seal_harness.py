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

ROOT = Path(__file__).resolve().parents[1]


def load(path: Path) -> dict:
    value = json.loads(path.read_text())
    assert isinstance(value, dict)
    return value


def canonical(value: dict) -> bytes:
    return json.dumps({key: item for key, item in value.items() if key != "evidence_identity"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def self_valid(value: dict) -> bool:
    return value.get("evidence_identity") == hashlib.sha256(canonical(value)).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def tree_digest(root: Path, files: list[str]) -> str:
    manifest = {name: sha(root / name) for name in files}
    return hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def junit(path: Path) -> tuple[int, int, int, int, float]:
    root = ET.parse(path).getroot()
    nodes = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    counts = tuple(sum(int(node.attrib.get(key, 0)) for node in nodes) for key in ("tests", "failures", "errors", "skipped"))
    return counts + (sum(float(node.attrib.get("time", 0)) for node in nodes),)


def write_immutable(path: Path, result: dict) -> None:
    stable = lambda value: {key: item for key, item in value.items() if key not in ("evidence_identity", "registered_test_duration_seconds")}
    if path.exists():
        old = load(path)
        require(self_valid(old), "existing seal is not self-valid")
        require(stable(old) == stable(result), "existing immutable seal differs")
        print(json.dumps(old, indent=2))
        return
    result["evidence_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round658_gate10_packaging_regression_contract.json")
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--install", type=Path, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-658-packaging-regression-seal-evidence.json")
    args = parser.parse_args()
    contract = load(args.contract)
    require(contract["status"] == "frozen-before-execution" and contract["frozen_before_execution"], "contract not frozen")
    checks: list[tuple[str, bool]] = []
    identities = contract["required_gate_evidence_identities"]
    focused, evidence_hashes = 0, {}
    for gate, (name, expected) in enumerate(identities.items(), 1):
        evidence = load(ROOT / "data" / name)
        require(evidence.get("gate") == gate and evidence.get("status") == "pass", name + " status differs")
        require(evidence.get("evidence_identity") == expected and self_valid(evidence), name + " identity differs")
        require(evidence.get("physical_execution_authorized") is False, name + " authority differs")
        focused += evidence["checks_passed"]
        evidence_hashes[name] = sha(ROOT / "data" / name)
    require(len(identities) == 9 and focused == contract["focused_checks"] == 144, "focused evidence differs")
    checks.append(("nine_gate_evidence_self_verified", True))

    installed = args.install.resolve()
    pyroot = installed / "share/worldmodel/python"
    template_root = installed / "share/worldmodel/examples/round658_physical_law_identification"
    sources = {}
    for relative in contract["required_source_installed_files"]:
        source, target = ROOT / relative, pyroot / relative
        require(target.is_file() and target.read_bytes() == source.read_bytes(), relative + " installed parity differs")
        sources[relative] = sha(source)
    checks.append(("nine_python_modules_installed_byte_exact", len(sources) == 9))
    clis = {}
    for name in contract["required_installed_clis"]:
        source, target = ROOT / name, installed / "bin" / name
        require(target.is_file() and target.read_bytes() == source.read_bytes(), name + " installed parity differs")
        require(subprocess.run([sys.executable, "-m", "py_compile", str(target)], capture_output=True).returncode == 0, name + " compile differs")
        clis[name] = sha(target)
    checks.append(("nine_clis_installed_byte_exact", len(clis) == 9))
    templates, examples = {}, {}
    for name in contract["required_installed_templates"]:
        source, target = ROOT / "specs" / name, template_root / name
        require(target.is_file() and target.read_bytes() == source.read_bytes(), name + " policy parity differs")
        templates[name] = sha(target)
    for name in contract["required_installed_examples"]:
        source, target = ROOT / "examples/round658_physical_law_identification" / name, template_root / name
        require(target.is_file() and target.read_bytes() == source.read_bytes(), name + " example parity differs")
        examples[name] = sha(target)
    checks.append(("nine_policies_and_ten_examples_installed_byte_exact", len(templates) == 9 and len(examples) == 10))
    source_digest = tree_digest(ROOT, contract["required_source_installed_files"])
    installed_digest = tree_digest(pyroot, contract["required_source_installed_files"])
    require(source_digest == installed_digest, "module digest differs")
    checks.append(("installed_module_digest_parity", True))

    harnesses = ["658_physical_law_identification_contract_harness.py", "658_trajectory_evidence_ingestion_harness.py", "658_interval_residual_construction_harness.py", "658_identifiability_analysis_harness.py", "658_feasible_parameter_contraction_harness.py", "658_hybrid_contact_identification_harness.py", "658_heldout_intervention_validation_harness.py", "658_typed_calibrated_law_revision_harness.py", "658_dynamic_calibrated_law_lifecycle_harness.py"]
    replay = {}
    for index, name in enumerate(harnesses):
        run = subprocess.run([sys.executable, str(ROOT / "experiments" / name)], cwd=ROOT, capture_output=True, text=True, timeout=1800)
        require(run.returncode == 0, name + " replay failed: " + run.stdout + run.stderr)
        evidence_name = list(identities)[index]
        evidence = load(ROOT / "data" / evidence_name)
        require(evidence["evidence_identity"] == identities[evidence_name] and self_valid(evidence), name + " replay identity differs")
        replay[name] = evidence["checks_passed"]
    checks.extend((("nine_harnesses_replay_144_checks", sum(replay.values()) == 144), ("replay_evidence_identities_stable", True)))
    predecessor = load(ROOT / "data" / contract["required_predecessor"]["file"])
    require(predecessor["evidence_identity"] == contract["required_predecessor"]["evidence_identity"] and self_valid(predecessor) and predecessor.get("seal_gate_closed") is True, "Round 657 seal differs")
    checks.append(("round657_predecessor_seal_preserved", True))
    compile_run = subprocess.run([sys.executable, "-m", "compileall", "-q", str(ROOT / "src"), *[str(ROOT / "experiments" / name) for name in harnesses]], capture_output=True, text=True, timeout=300)
    require(compile_run.returncode == 0, "Python compile differs")
    checks.append(("strict_python_compile", True))
    environment = dict(os.environ); environment["CL"] = (environment.get("CL", "") + " /WX").strip()
    native = subprocess.run(["cmake", "--build", str(args.build.resolve()), "--config", "Release", "--target", "worldmodel_action_filter", "--parallel", "8"], env=environment, capture_output=True, text=True, timeout=1800)
    require(native.returncode == 0, "strict native build failed: " + native.stdout + native.stderr)
    checks.append(("strict_native_library_build", True))
    tests, failures, errors, skipped, duration = junit(args.junit)
    require(tests == contract["preseal_registered_tests"] and failures == errors == skipped == 0, "complete preseal regression differs")
    checks.append(("complete_599_test_preseal_regression", True))

    with tempfile.TemporaryDirectory(prefix="wm658-seal-") as temporary:
        output = Path(temporary) / "result.json"
        journey_environment = dict(os.environ); journey_environment["PYTHONPATH"] = str(pyroot)
        round657_root = installed / "share/worldmodel/examples/round657_physical_law_compiler"
        run = subprocess.run([sys.executable, str(installed / "bin/run_dynamic_calibrated_law_lifecycle.py"), "--gate8-evidence", str(ROOT / "data/round-658-typed-calibrated-law-revision-evidence.json"), "--gate7-evidence", str(ROOT / "data/round-658-heldout-intervention-validation-evidence.json"), "--heldout-certificate", str(ROOT / "data/round-658-heldout-intervention-validation-certificate.json"), "--smooth-certificate", str(ROOT / "data/round-658-feasible-parameter-contraction-certificate.json"), "--contact-certificate", str(ROOT / "data/round-658-hybrid-contact-identification-certificate.json"), "--gate8-policy", str(template_root / "round658_gate8_typed_calibrated_law_revision_policy.json"), "--policy", str(template_root / "round658_gate9_dynamic_calibrated_law_lifecycle_policy.json"), "--sequence", str(template_root / "dynamic-calibrated-law-sequence.json"), "--round657-gate1-evidence", str(ROOT / "data/round-657-physical-law-compiler-contract-evidence.json"), "--round657-gate2-evidence", str(ROOT / "data/round-657-dimension-dag-validation-evidence.json"), "--round657-gate2-policy", str(round657_root / "round657_gate2_dimension_dag_validation_policy.json"), "--round657-gate3-policy", str(round657_root / "round657_gate3_interval_evaluation_policy.json"), "--law-set", str(round657_root / "seven-family-typed-laws.json"), "--base-bindings", str(round657_root / "interval-bindings.json"), "--output", str(output)], cwd=pyroot, env=journey_environment, capture_output=True, text=True, timeout=1800)
        require(run.returncode == 0, "installed journey differs: " + run.stdout + run.stderr)
        receipt = load(output)
        gate9 = load(ROOT / "data/round-658-dynamic-calibrated-law-lifecycle-evidence.json")
        require(receipt["dynamic_calibrated_law_lifecycle_receipt_id"] == gate9["dynamic_calibrated_law_lifecycle_receipt_id"], "installed receipt differs")
    checks.extend((("installed_dynamic_zero_code_journey_executes", True), ("fresh_load_update_delete_abstain_reload_preserved", receipt["upsert_count"] == 3 and receipt["delete_count"] == 1 and receipt["event_count"] == 4), ("deleted_revision_not_reused_and_fresh_recompile_preserved", receipt["deleted_revision_reuse_prevented"] and not receipt["prior_revision_reused"] and receipt["event_certificates"][2]["abstention_reason"] == "no_active_calibrated_law" and receipt["event_certificates"][1]["typed_calibrated_law_revision_receipt_id"] != receipt["event_certificates"][0]["typed_calibrated_law_revision_receipt_id"]), ("nonvisual_no_training_hardware_deployment_or_authority", not receipt["visual_processing_performed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"]), ("round658_truth_boundary_preserved", receipt["proposal_only"] and receipt["dynamic_fixture_only"] and not receipt["external_calibration_claimed"] and not receipt["safety_approval_received"])))
    require(len(checks) == 16 and all(value for _, value in checks), "seal checks differ")
    result = {"schema":"worldmodel.round658.packaging-regression-seal-evidence.v1","status":"pass","round":658,"gate":10,"seal_gate_closed":True,"checks":[{"name":name,"passed":value} for name,value in checks],"checks_passed":16,"checks_total":16,"contract_sha256":sha(args.contract),"authoritative_focused_checks_passed":focused,"authoritative_evidence_file_sha256":evidence_hashes,"focused_harness_replay_checks":replay,"installed_python_files":len(sources),"installed_cli_files":len(clis),"installed_template_files":len(templates),"installed_example_files":len(examples),"source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,"predecessor_round":657,"predecessor_evidence_identity":predecessor["evidence_identity"],"preseal_registered_tests_passed":tests,"sealed_registered_tests_total":contract["sealed_registered_tests"],"registered_test_duration_seconds":duration,"implementation_verdict":"bounded_evidence_bound_physical_law_identification_round_sealed","full_product_evidence_verdict":"authentic_training_external_calibration_hardware_and_safety_evidence_missing","dynamic_calibrated_law_lifecycle_receipt_id":receipt["dynamic_calibrated_law_lifecycle_receipt_id"],"actual_training_percent":2,"authentic_training_runs_accepted":0,"authentic_external_evaluation_cases_accepted":0,"authentic_hardware_trials_accepted":0,"visual_processing_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    write_immutable(args.output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
