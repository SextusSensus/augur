from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

from src.round677_external_feasibility_response import Round677FeasibilityResponseError, load_and_validate, validate
from src.round677_external_target_declaration import canonical_id


OUTPUT = Path("build-round677-activation/external-feasibility-preflight.json")


def fixture() -> dict:
    return {
        "schema": "worldmodel.round677.external-feasibility-response.v1",
        "round": 677,
        "source_reply": {"channel": "TEST", "received_at_utc": "2026-08-22T12:00:00Z", "sha256": "1" * 64, "repository_path": "TEST-ONLY/reply.txt"},
        "responder": {"organization": "TEST-ORG", "facility": "TEST-LAB", "name_or_role": "TEST-ROLE", "contact_identifier": "TEST-CONTACT"},
        "access": {"external_research_access_available": True, "nondispatching_shadow_allowed": True, "structured_logs_exportable": True, "minimum_256_batches_feasible": True},
        "robot": {"manufacturer": "TEST", "model": "TEST-7DOF", "stable_identity": "TEST-ROBOT", "joint_count": 7, "controller": "TEST-CONTROLLER", "firmware_or_revision": "TEST-REV", "middleware_version": "TEST-ROS", "command_interface": "TEST-COMMAND", "state_rate_hz": 1000, "clock_domain": "TEST-CLOCK"},
        "telemetry_fields": ["sequence_number", "controller_timestamp", "joint_position", "joint_velocity", "end_effector_pose", "gripper_state", "issued_action", "safety_state"],
        "perception": {"structured_object_state_available": True, "calibration_identity_available": True, "covariance_available": True, "occlusion_state_available": True, "raw_source_commitment_available": True},
        "independent_roles": {"safety_owner_available": True, "source_auditor_available": True, "separate_outcome_custodian_available": True, "roles_are_distinct": True},
        "publication_conditions": "TEST-ONLY",
        "authority": {"reply_authenticity_verified": False, "external_evidence_accepted": False, "hardware_dispatch_authorized": False, "deployment_approved": False, "physical_execution_authorized": False},
    }


def set_path(value: dict, path: tuple[str, ...], replacement: object) -> None:
    cursor = value
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = replacement


def main() -> int:
    checks = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": passed, "detail": detail})

    base = fixture()
    normalized = validate(base)
    check("valid_test_fixture_accepted", True, normalized["feasibility_response_id"])
    check("no_authority_granted", not any(normalized["authority"].values()), "all authority false")
    cases = [
        ("wrong_schema_rejected", ("schema",), "wrong"),
        ("malformed_reply_hash_rejected", ("source_reply", "sha256"), "bad"),
        ("timezone_free_date_rejected", ("source_reply", "received_at_utc"), "2026-08-22T12:00:00"),
        ("blank_responder_rejected", ("responder", "organization"), ""),
        ("unavailable_access_rejected", ("access", "external_research_access_available"), False),
        ("dispatching_only_rejected", ("access", "nondispatching_shadow_allowed"), False),
        ("nonexportable_logs_rejected", ("access", "structured_logs_exportable"), False),
        ("insufficient_population_rejected", ("access", "minimum_256_batches_feasible"), False),
        ("nonseven_joint_target_rejected", ("robot", "joint_count"), 6),
        ("nonfinite_rate_rejected", ("robot", "state_rate_hz"), float("nan")),
        ("missing_sequence_rejected", ("telemetry_fields",), [x for x in base["telemetry_fields"] if x != "sequence_number"]),
        ("missing_covariance_rejected", ("perception", "covariance_available"), False),
        ("missing_occlusion_rejected", ("perception", "occlusion_state_available"), False),
        ("missing_safety_owner_rejected", ("independent_roles", "safety_owner_available"), False),
        ("missing_custodian_rejected", ("independent_roles", "separate_outcome_custodian_available"), False),
        ("nondistinct_roles_rejected", ("independent_roles", "roles_are_distinct"), False),
        ("authenticity_self_grant_rejected", ("authority", "reply_authenticity_verified"), True),
        ("evidence_self_grant_rejected", ("authority", "external_evidence_accepted"), True),
        ("dispatch_self_grant_rejected", ("authority", "hardware_dispatch_authorized"), True),
    ]
    for name, path, replacement in cases:
        candidate = copy.deepcopy(base)
        set_path(candidate, path, replacement)
        try:
            validate(candidate)
            check(name, False, "adversarial response unexpectedly accepted")
        except Round677FeasibilityResponseError as exc:
            check(name, True, str(exc))
    try:
        validate(json.loads(Path("examples/round677_external_target/feasibility-response.template.json").read_text()))
        check("blank_template_rejected", False, "blank template unexpectedly accepted")
    except Round677FeasibilityResponseError as exc:
        check("blank_template_rejected", True, str(exc))
    with tempfile.TemporaryDirectory(prefix="round677-feasibility-") as temporary:
        root = Path(temporary)
        reply = root / "lab-reply.txt"
        reply.write_bytes(b"TEST-ONLY LAB REPLY BYTES\n")
        bound = copy.deepcopy(base)
        bound["source_reply"]["repository_path"] = reply.name
        bound["source_reply"]["sha256"] = hashlib.sha256(reply.read_bytes()).hexdigest()
        response = root / "feasibility.json"
        response.write_text(json.dumps(bound), encoding="utf-8")
        loaded = load_and_validate(response)
        check("source_reply_bytes_bound", loaded["source_reply_bytes_verified"] is True, loaded["source_reply"]["sha256"])
        reply.write_bytes(b"TAMPERED\n")
        try:
            load_and_validate(response)
            check("tampered_source_reply_rejected", False, "tampered reply accepted")
        except Round677FeasibilityResponseError as exc:
            check("tampered_source_reply_rejected", True, str(exc))
        missing = copy.deepcopy(bound)
        missing["source_reply"]["repository_path"] = "missing.txt"
        response.write_text(json.dumps(missing), encoding="utf-8")
        try:
            load_and_validate(response)
            check("missing_source_reply_rejected", False, "missing reply accepted")
        except Round677FeasibilityResponseError as exc:
            check("missing_source_reply_rejected", True, str(exc))
        escaping = copy.deepcopy(bound)
        escaping["source_reply"]["repository_path"] = "../outside.txt"
        response.write_text(json.dumps(escaping), encoding="utf-8")
        try:
            load_and_validate(response)
            check("path_escape_rejected", False, "escaping reply path accepted")
        except Round677FeasibilityResponseError as exc:
            check("path_escape_rejected", True, str(exc))
    result = {
        "schema": "worldmodel.round677.external-feasibility-preflight.v1",
        "round": 677,
        "purpose": "structural onboarding assurance only",
        "external_response_received": False,
        "external_evidence_accepted": False,
        "dispatch_authorized": False,
        "checks_passed": sum(row["passed"] for row in checks),
        "checks_total": len(checks),
        "checks": checks,
    }
    result["accepted"] = result["checks_passed"] == result["checks_total"]
    result["evidence_id"] = canonical_id(result)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
