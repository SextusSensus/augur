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

from src.dynamic_law_provider import DynamicLawProviderError, run_dynamic_law_provider
from src.variable_scene_reasoning_contract import canonical

G8 = ROOT / "data/round-657-law-compiled-embodied-selection-evidence.json"
G7 = ROOT / "data/round-657-heldout-law-composition-evidence.json"
G1 = ROOT / "data/round-657-physical-law-compiler-contract-evidence.json"
G2 = ROOT / "data/round-657-dimension-dag-validation-evidence.json"
G3P = ROOT / "specs/round657_gate3_interval_evaluation_policy.json"
G8P = ROOT / "specs/round657_gate8_reachable_embodied_selection_policy.json"
POLICY = ROOT / "specs/round657_gate9_dynamic_law_provider_policy.json"
SEQUENCE = ROOT / "examples/round657_physical_law_compiler/dynamic-law-sequence.json"
EXAMPLE = SEQUENCE.parent
FILES = (
    "embodied-rollout-law.json", "embodied-selection-request.json",
    "embodied-rollout-law-explicit-euler.json", "embodied-selection-request-reverse-goal.json",
)


def build(g8=G8, policy=POLICY, sequence=SEQUENCE, frozen=True):
    return run_dynamic_law_provider(
        g8, G7, G1, G2, G3P, G8P, policy, sequence,
        enforce_frozen_inputs=frozen,
    )


def prepare(directory: Path) -> tuple[dict, Path]:
    for name in FILES:
        shutil.copy2(EXAMPLE / name, directory / name)
    value = json.loads(SEQUENCE.read_text())
    path = directory / "sequence.json"
    path.write_bytes(canonical(value))
    return value, path


def refused(callable_):
    try:
        callable_()
        return False
    except (ValueError, KeyError, TypeError, OSError):
        return True


def main() -> int:
    inputs = (G8, G7, G1, G2, G3P, G8P, POLICY, SEQUENCE) + tuple(EXAMPLE / x for x in FILES)
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    result = build()
    rows = result["event_certificates"]
    checks = []

    def check(name, predicate):
        checks.append({"name": name, "passed": bool(predicate)})

    check("gate8_selection_evidence_is_exact_and_self_verified",
          result["round_657_gate8_evidence_identity"] == "ae49cbdcff4ffcbfdf127b247f796ce390241e1be8a5ffd7500c17b505fb4c85"
          and result["round_657_gate8_receipt_id"] == "2022ca443f7dc1425aa01794af37429451eff70fbbc93f3e52df755f4b6e5b32")
    check("four_strict_events_cover_three_upserts_one_delete_and_final_active_law",
          [x["sequence"] for x in rows] == [1, 2, 3, 4] and result["event_count"] == 4
          and result["upsert_count"] == 3 and result["delete_count"] == 1
          and result["final_active_law_count"] == 1)
    check("initial_load_reproduces_gate8_action_and_receipt",
          rows[0]["selected_action_id"] == "gentle-forward"
          and rows[0]["law_compiled_selection_receipt_id"] == result["round_657_gate8_receipt_id"])
    check("law_update_is_fresh_dimensionally_valid_and_changes_reachable_selection_certificate",
          rows[1]["selected_action_id"] == "gentle-forward"
          and rows[1]["law_sha256"] != rows[0]["law_sha256"]
          and rows[1]["law_compiled_selection_receipt_id"] != rows[0]["law_compiled_selection_receipt_id"]
          and rows[1]["selection_margin"] != rows[0]["selection_margin"])
    check("delete_removes_executable_law_and_abstains_without_stale_receipt",
          rows[2]["active_law_count"] == 0 and rows[2]["status"] == "abstained"
          and rows[2]["abstention_reason"] == "no_active_law"
          and rows[2]["law_compiled_selection_receipt_id"] is None
          and not rows[2]["fresh_recomputation_executed"])
    check("fresh_reload_with_changed_goal_and_candidates_recomputes_reverse_action",
          rows[3]["selected_action_id"] == "reverse" and rows[3]["selection_margin"] > .01
          and rows[3]["request_sha256"] != rows[0]["request_sha256"]
          and rows[3]["law_compiled_selection_receipt_id"] != rows[0]["law_compiled_selection_receipt_id"])
    check("every_upsert_binds_exact_law_and_request_content_hashes",
          all(hashlib.sha256((EXAMPLE / event[f"{kind}_file"]).read_bytes()).hexdigest()
                  == event[f"{kind}_sha256"] == row[f"{kind}_sha256"]
              for event, row in zip(json.loads(SEQUENCE.read_text())["events"], rows)
              if event["operation"] == "upsert" for kind in ("law", "request")))
    check("event_and_complete_receipt_identities_are_canonical",
          all(x["event_receipt_id"] == hashlib.sha256(canonical({k: v for k, v in x.items() if k != "event_receipt_id"})).hexdigest() for x in rows)
          and result["dynamic_law_provider_receipt_id"] == hashlib.sha256(canonical({k: v for k, v in result.items() if k != "dynamic_law_provider_receipt_id"})).hexdigest())

    with tempfile.TemporaryDirectory(prefix="wm657-g9-") as temporary:
        directory = Path(temporary)
        sequence, path = prepare(directory)
        output = directory / "nested/result.json"
        command = [sys.executable, str(ROOT / "run_dynamic_law_provider.py"),
                   "--gate8-evidence", str(G8), "--gate7-evidence", str(G7),
                   "--gate1-evidence", str(G1), "--base-gate2-evidence", str(G2),
                   "--gate3-policy", str(G3P), "--gate8-policy", str(G8P),
                   "--policy", str(POLICY), "--sequence", str(SEQUENCE), "--output", str(output)]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_and_repeated_execution_are_deterministic_and_source_immutable",
              run.returncode == 0 and cli.get("dynamic_law_provider_receipt_id")
              == result["dynamic_law_provider_receipt_id"] == build()["dynamic_law_provider_receipt_id"]
              and before == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})

        stale = copy.deepcopy(sequence); stale["events"][1]["sequence"] = 1
        stale_path = directory / "stale-sequence.json"; stale_path.write_bytes(canonical(stale))
        revision = copy.deepcopy(sequence); revision["events"][1]["revision"] = 1
        revision_path = directory / "stale-revision.json"; revision_path.write_bytes(canonical(revision))
        check("nonmonotonic_sequence_and_stale_revision_fail_closed",
              refused(lambda: build(sequence=stale_path, frozen=False))
              and refused(lambda: build(sequence=revision_path, frozen=False)))

        unknown = copy.deepcopy(sequence); unknown["events"][0]["operation"] = "rename"
        unknown_path = directory / "unknown.json"; unknown_path.write_bytes(canonical(unknown))
        deletion = copy.deepcopy(sequence); deletion["events"][0] = {
            "sequence": 1, "operation": "delete", "law_key": "missing", "revision": 1,
            "expected_status": "abstained", "expected_selected_action_id": None,
        }
        deletion_path = directory / "unknown-delete.json"; deletion_path.write_bytes(canonical(deletion))
        check("unknown_operation_and_delete_unknown_key_fail_closed",
              refused(lambda: build(sequence=unknown_path, frozen=False))
              and refused(lambda: build(sequence=deletion_path, frozen=False)))

        escape = copy.deepcopy(sequence); escape["events"][0]["law_file"] = "../outside.json"
        escape_path = directory / "escape.json"; escape_path.write_bytes(canonical(escape))
        missing = copy.deepcopy(sequence); missing["events"][0]["request_file"] = "missing.json"
        missing_path = directory / "missing.json.sequence"; missing_path.write_bytes(canonical(missing))
        check("path_escape_and_missing_dynamic_files_fail_closed",
              refused(lambda: build(sequence=escape_path, frozen=False))
              and refused(lambda: build(sequence=missing_path, frozen=False)))

        substitution = copy.deepcopy(sequence); substitution["events"][0]["law_sha256"] = "0" * 64
        substitution_path = directory / "substitution.json"; substitution_path.write_bytes(canonical(substitution))
        check("undeclared_dynamic_content_substitution_fails_closed",
              refused(lambda: build(sequence=substitution_path, frozen=False)))

        invalid_law = json.loads((directory / FILES[2]).read_text())
        invalid_law["laws"][0]["outputs"][1]["dimension_vector"] = [0] * 7
        invalid_law_path = directory / FILES[2]; invalid_law_path.write_bytes(canonical(invalid_law))
        bad_law = copy.deepcopy(sequence)
        bad_law["events"][1]["law_sha256"] = hashlib.sha256(invalid_law_path.read_bytes()).hexdigest()
        bad_law_path = directory / "bad-law-sequence.json"; bad_law_path.write_bytes(canonical(bad_law))
        invalid_law_refused = refused(lambda: build(sequence=bad_law_path, frozen=False))
        shutil.copy2(EXAMPLE / FILES[2], directory / FILES[2])
        prepare_request = json.loads((directory / FILES[3]).read_text())
        prepare_request["common_bindings"]["parameter_intervals"]["mass"] = [-1.0, 1.0]
        bad_request_path = directory / FILES[3]; bad_request_path.write_bytes(canonical(prepare_request))
        bad_request = copy.deepcopy(sequence)
        bad_request["events"][3]["request_sha256"] = hashlib.sha256(bad_request_path.read_bytes()).hexdigest()
        bad_request_path_sequence = directory / "bad-request-sequence.json"; bad_request_path_sequence.write_bytes(canonical(bad_request))
        check("invalid_updated_law_and_invalid_fresh_request_fail_closed",
              invalid_law_refused
              and refused(lambda: build(sequence=bad_request_path_sequence, frozen=False)))

        gate8 = json.loads(G8.read_text()); gate8["evidence_identity"] = "0" * 64
        bad_gate8 = directory / "bad-gate8.json"; bad_gate8.write_bytes(canonical(gate8))
        check("stale_predecessor_evidence_fails_closed",
              refused(lambda: build(g8=bad_gate8, frozen=False)))

    check("dynamic_provider_is_fixture_only_without_training_dispatch_or_authority",
          result["fresh_law_loading_executed"] and result["law_update_executed"]
          and result["law_delete_executed"] and result["deleted_law_execution_prevented"]
          and not result["prior_selection_reused"] and result["proposal_only"]
          and result["dynamic_fixture_only"] and not result["external_service_started"]
          and not any(result[x] for x in (
              "visual_processing_performed", "training_executed", "hardware_dispatch_performed",
              "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(x["passed"] for x in checks)
    evidence = {
        "schema": "worldmodel.round657.dynamic-law-provider-evidence.v1",
        "round": 657, "gate": 9, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_657_gate8_evidence_identity": result["round_657_gate8_evidence_identity"],
        "round_657_gate8_receipt_id": result["round_657_gate8_receipt_id"],
        "dynamic_law_provider_receipt_id": result["dynamic_law_provider_receipt_id"],
        "event_count": result["event_count"], "upsert_count": result["upsert_count"],
        "delete_count": result["delete_count"], "abstention_count": result["abstention_count"],
        "final_selected_action_id": rows[-1]["selected_action_id"],
        "fresh_law_loading_executed": True, "law_update_executed": True,
        "law_delete_executed": True, "deleted_law_execution_prevented": True,
        "prior_selection_reused": False, "proposal_only": True,
        "dynamic_fixture_only": True, "external_service_started": False,
        "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-657-dynamic-law-provider-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
