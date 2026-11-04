from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.dynamic_calibrated_law_lifecycle import run_dynamic_calibrated_law_lifecycle
from src.variable_scene_reasoning_contract import canonical

G8 = ROOT / "data/round-658-typed-calibrated-law-revision-evidence.json"
G7 = ROOT / "data/round-658-heldout-intervention-validation-evidence.json"
HELDOUT = ROOT / "data/round-658-heldout-intervention-validation-certificate.json"
SMOOTH = ROOT / "data/round-658-feasible-parameter-contraction-certificate.json"
CONTACT = ROOT / "data/round-658-hybrid-contact-identification-certificate.json"
G8P = ROOT / "specs/round658_gate8_typed_calibrated_law_revision_policy.json"
POLICY = ROOT / "specs/round658_gate9_dynamic_calibrated_law_lifecycle_policy.json"
EXAMPLE = ROOT / "examples/round658_physical_law_identification"
SEQUENCE = EXAMPLE / "dynamic-calibrated-law-sequence.json"
R657_G1 = ROOT / "data/round-657-physical-law-compiler-contract-evidence.json"
R657_G2 = ROOT / "data/round-657-dimension-dag-validation-evidence.json"
R657_G2P = ROOT / "specs/round657_gate2_dimension_dag_validation_policy.json"
R657_G3P = ROOT / "specs/round657_gate3_interval_evaluation_policy.json"
LAW_SET = ROOT / "examples/round657_physical_law_compiler/seven-family-typed-laws.json"
BASE = ROOT / "examples/round657_physical_law_compiler/interval-bindings.json"
REQUESTS = ("typed-calibrated-law-revision-request.json", "typed-calibrated-law-revision-request-wide-prior.json")


def build(g8=G8, policy=POLICY, sequence=SEQUENCE, base=BASE, frozen=True):
    return run_dynamic_calibrated_law_lifecycle(G8 if g8 is None else g8, G7, HELDOUT, SMOOTH, CONTACT, G8P, policy, sequence, R657_G1, R657_G2, R657_G2P, R657_G3P, LAW_SET, base, enforce_frozen_inputs=frozen)


def refused(fn) -> bool:
    try:
        fn()
        return False
    except (ValueError, KeyError, TypeError, OSError, ZeroDivisionError):
        return True


def prepare(root: Path) -> tuple[dict, Path, Path]:
    current = root / "round658_physical_law_identification"
    previous = root / "round657_physical_law_compiler"
    current.mkdir(parents=True)
    previous.mkdir(parents=True)
    for name in REQUESTS:
        shutil.copy2(EXAMPLE / name, current / name)
    shutil.copy2(BASE, previous / BASE.name)
    value = json.loads(SEQUENCE.read_text())
    path = current / "sequence.json"
    path.write_bytes(canonical(value))
    return value, path, previous / BASE.name


def main() -> int:
    inputs = (G8, G7, HELDOUT, SMOOTH, CONTACT, G8P, POLICY, SEQUENCE, R657_G1, R657_G2, R657_G2P, R657_G3P, LAW_SET, BASE) + tuple(EXAMPLE / name for name in REQUESTS)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    rows = result["event_certificates"]
    checks = []

    def check(name, passed):
        checks.append({"name": name, "passed": bool(passed)})

    check("gate8_evidence_and_receipt_are_exact_and_self_verified", result["round_658_gate8_evidence_identity"] == "76366b031dbf5e7e41f9a69beee0806f6b6c07736ce01aaae70873820860a0fe" and result["round_658_gate8_receipt_id"] == "3935e4d89ef59bf0243c5a99c5ab778d7c86e2a3866466b2569bfbe35a85f78f")
    check("four_consecutive_events_cover_load_update_delete_reload", [row["sequence"] for row in rows] == [1, 2, 3, 4] and result["upsert_count"] == 3 and result["delete_count"] == 1 and result["final_active_revision_count"] == 1)
    check("initial_load_exactly_reproduces_gate8_revision", rows[0]["typed_calibrated_law_revision_receipt_id"] == result["round_658_gate8_receipt_id"] and rows[0]["calibrated_law_revision_id"] == "d67c063e943ee7c7c1f78178c4fafdf7b62e86a10e957a89c12aa261c80c5d86")
    check("fresh_changed_request_produces_distinct_revision_and_consequence_certificate", rows[1]["request_sha256"] != rows[0]["request_sha256"] and rows[1]["typed_calibrated_law_revision_receipt_id"] != rows[0]["typed_calibrated_law_revision_receipt_id"] and rows[1]["aggregate_consequence_width_ratio"] != rows[0]["aggregate_consequence_width_ratio"])
    check("delete_abstains_and_carries_no_stale_revision_receipt", rows[2]["status"] == "abstained" and rows[2]["active_revision_count"] == 0 and rows[2]["typed_calibrated_law_revision_receipt_id"] is None and not rows[2]["fresh_recomputation_executed"])
    check("reload_recomputes_original_content_after_delete", rows[3]["fresh_recomputation_executed"] and rows[3]["typed_calibrated_law_revision_receipt_id"] == rows[0]["typed_calibrated_law_revision_receipt_id"] and rows[3]["event_receipt_id"] != rows[0]["event_receipt_id"])
    check("every_upsert_binds_exact_request_content", all(hashlib.sha256((EXAMPLE / event["request_file"]).read_bytes()).hexdigest() == event["request_sha256"] == row["request_sha256"] for event, row in zip(json.loads(SEQUENCE.read_text())["events"], rows) if event["operation"] == "upsert"))
    check("all_event_and_lifecycle_receipts_are_content_addressed", all(row["event_receipt_id"] == hashlib.sha256(canonical({k: v for k, v in row.items() if k != "event_receipt_id"})).hexdigest() for row in rows) and result["dynamic_calibrated_law_lifecycle_receipt_id"] == hashlib.sha256(canonical({k: v for k, v in result.items() if k != "dynamic_calibrated_law_lifecycle_receipt_id"})).hexdigest())

    with tempfile.TemporaryDirectory(prefix="wm658-g9-") as temporary:
        directory = Path(temporary)
        sequence, path, base = prepare(directory)
        check("relocatable_declarative_sequence_reproduces_receipt", build(sequence=path, base=base, frozen=False)["dynamic_calibrated_law_lifecycle_receipt_id"] == result["dynamic_calibrated_law_lifecycle_receipt_id"])
        output = directory / "result.json"
        command = [sys.executable, str(ROOT / "run_dynamic_calibrated_law_lifecycle.py"), "--gate8-evidence", str(G8), "--gate7-evidence", str(G7), "--heldout-certificate", str(HELDOUT), "--smooth-certificate", str(SMOOTH), "--contact-certificate", str(CONTACT), "--gate8-policy", str(G8P), "--policy", str(POLICY), "--sequence", str(SEQUENCE), "--round657-gate1-evidence", str(R657_G1), "--round657-gate2-evidence", str(R657_G2), "--round657-gate2-policy", str(R657_G2P), "--round657-gate3-policy", str(R657_G3P), "--law-set", str(LAW_SET), "--base-bindings", str(BASE), "--output", str(output)]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_all_inputs_are_immutable", run.returncode == 0 and cli.get("dynamic_calibrated_law_lifecycle_receipt_id") == result["dynamic_calibrated_law_lifecycle_receipt_id"] == build()["dynamic_calibrated_law_lifecycle_receipt_id"] and before == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
        stale = copy.deepcopy(sequence); stale["events"][1]["sequence"] = 1
        stale_path = path.parent / "stale.json"; stale_path.write_bytes(canonical(stale))
        old = copy.deepcopy(sequence); old["events"][1]["revision"] = 1
        old_path = path.parent / "old.json"; old_path.write_bytes(canonical(old))
        check("stale_sequence_and_stale_revision_fail_closed", refused(lambda: build(sequence=stale_path, base=base, frozen=False)) and refused(lambda: build(sequence=old_path, base=base, frozen=False)))
        unknown = copy.deepcopy(sequence); unknown["events"][0]["operation"] = "rename"
        unknown_path = path.parent / "unknown.json"; unknown_path.write_bytes(canonical(unknown))
        deletion = copy.deepcopy(sequence); deletion["events"][0] = {"sequence":1,"operation":"delete","law_key":"missing","revision":1,"expected_status":"abstained"}
        deletion_path = path.parent / "unknown-delete.json"; deletion_path.write_bytes(canonical(deletion))
        check("unknown_operation_and_unknown_delete_fail_closed", refused(lambda: build(sequence=unknown_path, base=base, frozen=False)) and refused(lambda: build(sequence=deletion_path, base=base, frozen=False)))
        escape = copy.deepcopy(sequence); escape["events"][0]["request_file"] = "../outside.json"
        escape_path = path.parent / "escape.json"; escape_path.write_bytes(canonical(escape))
        substitution = copy.deepcopy(sequence); substitution["events"][0]["request_sha256"] = "0" * 64
        substitution_path = path.parent / "substitution.json"; substitution_path.write_bytes(canonical(substitution))
        check("path_escape_and_content_substitution_fail_closed", refused(lambda: build(sequence=escape_path, base=base, frozen=False)) and refused(lambda: build(sequence=substitution_path, base=base, frozen=False)))
        bad_request = json.loads((path.parent / REQUESTS[1]).read_text()); bad_request["declared_prior_intervals"]["mass"] = [2.0, 2.1]
        bad_request_path = path.parent / REQUESTS[1]; bad_request_path.write_bytes(canonical(bad_request))
        bad_sequence = copy.deepcopy(sequence); bad_sequence["events"][1]["request_sha256"] = hashlib.sha256(bad_request_path.read_bytes()).hexdigest()
        bad_sequence_path = path.parent / "bad-request.json"; bad_sequence_path.write_bytes(canonical(bad_sequence))
        check("fresh_but_invalid_revision_request_fails_closed", refused(lambda: build(sequence=bad_sequence_path, base=base, frozen=False)))
        bad_gate8 = json.loads(G8.read_text()); bad_gate8["evidence_identity"] = "0" * 64
        bad_gate8_path = path.parent / "bad-gate8.json"; bad_gate8_path.write_bytes(canonical(bad_gate8))
        check("stale_predecessor_evidence_fails_closed", refused(lambda: build(g8=bad_gate8_path, sequence=path, base=base, frozen=False)))
    check("lifecycle_is_fixture_only_without_training_dispatch_or_authority", result["all_expectations_match"] and result["revision_update_executed"] and result["revision_delete_executed"] and result["deleted_revision_reuse_prevented"] and not result["prior_revision_reused"] and result["proposal_only"] and result["dynamic_fixture_only"] and not result["external_calibration_claimed"] and not any(result[name] for name in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round658.dynamic-calibrated-law-lifecycle-evidence.v1","round":658,"gate":9,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_658_gate8_evidence_identity":result["round_658_gate8_evidence_identity"],"round_658_gate8_receipt_id":result["round_658_gate8_receipt_id"],"dynamic_calibrated_law_lifecycle_receipt_id":result["dynamic_calibrated_law_lifecycle_receipt_id"],"event_count":result["event_count"],"upsert_count":result["upsert_count"],"delete_count":result["delete_count"],"final_active_revision_count":result["final_active_revision_count"],"revision_update_executed":True,"revision_delete_executed":True,"deleted_revision_reuse_prevented":True,"prior_revision_reused":False,"proposal_only":True,"dynamic_fixture_only":True,"external_calibration_claimed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-dynamic-calibrated-law-lifecycle-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-dynamic-calibrated-law-lifecycle-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
