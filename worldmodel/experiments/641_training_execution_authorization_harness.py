#!/usr/bin/env python3
"""Round 641 Gate 1 authorization/refusal Gauntlet."""
from __future__ import annotations
import copy, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_training_execution_authorization import PHRASE, ROUND640_SEAL, build_authorization, compile_authorization, inspect_authorization

SOURCE = ROOT / "examples/round641_execution_authorization/request.json"
PACKAGE = ROOT / "packages/round-641-training-execution-authorization"
EVIDENCE = ROOT / "data/round-641-training-execution-authorization-evidence.json"

def rejected(value: dict) -> bool:
    try: compile_authorization(value)
    except ContractValidationError: return True
    return False

def main() -> int:
    built = build_authorization(SOURCE, PACKAGE)["authorization"]
    checks: list[dict[str, object]] = []
    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})
    check("draft_stops_without_external_dataset", built["status"] == "blocked" and built["blockers"] == ["external_dataset_missing", "external_dataset_declaration_missing", "explicit_training_authorization_missing"])
    check("round640_seal_bound", built["round640_seal_identity"] == ROUND640_SEAL)
    check("zero_execution_in_draft", built["optimizer_steps"] == built["checkpoint_writes"] == 0 and built["actual_training_executed"] is False)
    check("zero_user_code", built["user_code_files_required"] == built["user_callbacks_required"] == 0)
    check("physical_authority_absent", not any(built[key] for key in ("hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")))
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory); dataset = temp / "external-trajectories.jsonl"; dataset.write_text('{"episode":"external-1"}\n', encoding="utf-8")
        request = json.loads(SOURCE.read_text()); request["dataset"] = {"path": str(dataset), "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(), "bytes": dataset.stat().st_size, "declared_external": True, "repository_fixture": False}; request["training"]["maximum_optimizer_steps"] = 17; request["authorization"] = {"requested_by": "external-user", "accepted_at_utc": "2026-08-18T12:00:00Z", "phrase": PHRASE, "permit_optimizer_steps": True, "permit_checkpoint_writes": True, "permit_blind_test": True}
        authorized = compile_authorization(request)
        check("content_bound_authorization_ready", authorized["status"] == "authorized_for_bounded_external_execution" and not authorized["blockers"])
        check("authorization_is_bounded", authorized["maximum_optimizer_steps"] == 17 and authorized["compute_device"] == "cpu")
        check("authorization_does_not_execute", authorized["optimizer_execution_authorized"] and authorized["optimizer_steps"] == 0 and authorized["actual_training_executed"] is False)
        changed = copy.deepcopy(request); changed["dataset"]["sha256"] = "0" * 64
        check("dataset_substitution_blocks", compile_authorization(changed)["blockers"] == ["external_dataset_content_mismatch"])
        changed = copy.deepcopy(request); changed["dataset"]["repository_fixture"] = True
        check("fixture_cannot_claim_external", "external_dataset_declaration_missing" in compile_authorization(changed)["blockers"])
        changed = copy.deepcopy(request); changed["authorization"]["phrase"] += " changed"
        check("consent_substitution_blocks", "explicit_training_authorization_missing" in compile_authorization(changed)["blockers"])
        changed = copy.deepcopy(request); changed["training"]["maximum_optimizer_steps"] = 100001
        check("unbounded_steps_rejected", rejected(changed))
        changed = copy.deepcopy(request); changed["output_directory"] = "../escape"
        check("output_traversal_rejected", rejected(changed))
        changed = copy.deepcopy(request); changed["authority"]["hardware_dispatch_permitted"] = True
        check("hardware_escalation_rejected", rejected(changed))
        request_path = temp / "request.json"; request_path.write_text(json.dumps(request), encoding="utf-8"); output = temp / "cli-output"
        completed = subprocess.run([sys.executable, str(ROOT / "build_platform_owned_training_execution_authorization.py"), "--request", str(request_path), "--output", str(output)], cwd=temp, capture_output=True, text=True)
        check("cli_and_relocation_pass", completed.returncode == 0 and inspect_authorization(output, request_path)["authorization"] == authorized)
    with tempfile.TemporaryDirectory() as directory:
        copied = Path(directory) / "package"; shutil.copytree(PACKAGE, copied); (copied / "authorization.json").write_text("{}", encoding="utf-8")
        try: inspect_authorization(copied, SOURCE); tamper = False
        except ContractValidationError: tamper = True
        check("package_tampering_rejected", tamper)
    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {"schema": "worldmodel.round641.training-execution-authorization-evidence.v1", "round": 641, "gate": 1, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "authorization_id": built["authorization_id"], "draft_status": built["status"], "authorized_probe_status": authorized["status"], "authorized_probe_optimizer_steps": 0, "actual_training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed != 16: raise SystemExit(json.dumps(evidence, indent=2))
    return 0

if __name__ == "__main__": raise SystemExit(main())
