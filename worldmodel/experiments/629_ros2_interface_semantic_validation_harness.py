#!/usr/bin/env python3
"""Gauntlet for generated ROS 2 interfaces and fail-closed semantic validation."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from worldmodel_msgs.msg import (
    Acknowledgement,
    ActionProposal,
    CommandDecision,
    ContractAnnouncement,
    ContractIdentity,
    FaultAudit,
    Heartbeat,
    Outcome,
    StateFrame,
    TypedVector,
)
from worldmodel_ros_bridge.validation import (
    ExpectedContract,
    SemanticRefusal,
    validate_acknowledgement,
    validate_contract_announcement,
    validate_decision,
    validate_fault_audit,
    validate_heartbeat,
    validate_outcome,
    validate_proposal,
    validate_state,
    validate_unique,
)


NOW = 1_000_000_000
HASH_A = "a" * 64
HASH_B = "b" * 64


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def identity() -> ContractIdentity:
    value = ContractIdentity()
    value.protocol_identity = "round629-preregistered-2026-08-17"
    value.manifest_identity = "manifest-628"
    value.selection_identity = "selection-628"
    value.session_id = "session-1"
    value.source_id = "source-1"
    value.embodiment_id = "arm6_gripper"
    value.vendor_id = "arm-vendor-a"
    value.epoch = 1
    value.cycle = 1
    value.sequence = 1
    value.monotonic_time_ns = NOW - 10
    value.valid_until_ns = NOW + 100
    value.physical_execution_authorized = False
    return value


def vector() -> TypedVector:
    value = TypedVector()
    value.family = "joint_position"
    value.channels = ["joint_1", "joint_2"]
    value.dimensions = ["angle", "angle"]
    value.values = [0.1, -0.2]
    return value


def fixtures():
    state = StateFrame(identity=identity(), state=vector(), frame_id="base", receipt_sha256=HASH_A)
    proposal = ActionProposal(identity=identity(), action=vector(), state_receipt_sha256=HASH_A,
                              proposal_sha256=HASH_B)
    decision = CommandDecision(identity=identity(), decision="command", command=vector(),
                               proposal_sha256=HASH_B, decision_sha256=HASH_A, reason="")
    ack = Acknowledgement(identity=identity(), decision_sha256=HASH_A,
                          device_receipt_sha256=HASH_B, accepted=True, reason="")
    outcome = Outcome(identity=identity(), device_receipt_sha256=HASH_B,
                      observed_state=vector(), outcome_sha256=HASH_A,
                      completed=True, reason="")
    heartbeat = Heartbeat(protocol_identity=identity().protocol_identity,
                          session_id=identity().session_id, source_id="source-1", epoch=1,
                          sequence=1, monotonic_time_ns=NOW - 10,
                          valid_until_ns=NOW + 100, healthy=True,
                          physical_execution_authorized=False)
    contract = ContractAnnouncement(protocol_identity=identity().protocol_identity,
        manifest_identity=identity().manifest_identity, selection_identity=identity().selection_identity,
        embodiment_id=identity().embodiment_id, vendor_id=identity().vendor_id,
        family="joint_position", channels=["joint_1", "joint_2"],
        dimensions=["angle", "angle"], lower_bounds=[-1.0, -1.0],
        upper_bounds=[1.0, 1.0], maximum_lifetime_ns=1000,
        reliable_required=True, transient_local_required=True,
        physical_execution_authorized=False)
    fault = FaultAudit(identity=identity(), severity="protective", fault_class="deadline",
                       semantic_decision="hold", related_receipt_sha256=HASH_A,
                       previous_audit_sha256=HASH_B, audit_sha256=HASH_A, latched=True,
                       dispatch_permitted=False, physical_execution_authorized=False)
    return state, proposal, decision, ack, outcome, heartbeat, fault, contract


EXPECTED = ExpectedContract(
    protocol_identity="round629-preregistered-2026-08-17",
    manifest_identity="manifest-628",
    selection_identity="selection-628",
    session_id="session-1",
    embodiment_id="arm6_gripper",
    vendor_id="arm-vendor-a",
    epoch=1,
    channels_by_family={"joint_position": ("joint_1", "joint_2")},
    dimensions_by_family={"joint_position": ("angle", "angle")},
    bounds_by_family={"joint_position": ((-1.0, 1.0), (-1.0, 1.0))},
    maximum_lifetime_ns=1_000,
)


def expect_refusal(name, message, validator, mutate):
    candidate = copy.deepcopy(message)
    mutate(candidate)
    try:
        validator(candidate, EXPECTED, NOW)
    except SemanticRefusal as exc:
        return {"name": name, "status": "pass", "fault_class": exc.fault_class}
    return {"name": name, "status": "fail", "fault_class": "accepted"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    state, proposal, decision, ack, outcome, heartbeat, fault, contract = fixtures()
    validate_state(state, EXPECTED, NOW)
    validate_proposal(proposal, EXPECTED, NOW)
    validate_decision(decision, EXPECTED, NOW)
    validate_acknowledgement(ack, EXPECTED, NOW)
    validate_outcome(outcome, EXPECTED, NOW)
    validate_heartbeat(heartbeat, EXPECTED.protocol_identity, EXPECTED.session_id,
                       NOW, EXPECTED.maximum_lifetime_ns)
    validate_fault_audit(fault, EXPECTED, NOW)
    validate_contract_announcement(contract, EXPECTED)
    refusals = [
        expect_refusal("protocol", state, validate_state,
                       lambda x: setattr(x.identity, "protocol_identity", "wrong")),
        expect_refusal("manifest", state, validate_state,
                       lambda x: setattr(x.identity, "manifest_identity", "wrong")),
        expect_refusal("selection", state, validate_state,
                       lambda x: setattr(x.identity, "selection_identity", "wrong")),
        expect_refusal("session", state, validate_state,
                       lambda x: setattr(x.identity, "session_id", "wrong")),
        expect_refusal("embodiment", state, validate_state,
                       lambda x: setattr(x.identity, "embodiment_id", "wrong")),
        expect_refusal("vendor", state, validate_state,
                       lambda x: setattr(x.identity, "vendor_id", "wrong")),
        expect_refusal("epoch", state, validate_state,
                       lambda x: setattr(x.identity, "epoch", 2)),
        expect_refusal("authority", state, validate_state,
                       lambda x: setattr(x.identity, "physical_execution_authorized", True)),
        expect_refusal("cycle", state, validate_state,
                       lambda x: setattr(x.identity, "cycle", 0)),
        expect_refusal("expired", state, validate_state,
                       lambda x: setattr(x.identity, "valid_until_ns", NOW - 1)),
        expect_refusal("future", state, validate_state,
                       lambda x: setattr(x.identity, "monotonic_time_ns", NOW + 1)),
        expect_refusal("lifetime", state, validate_state,
                       lambda x: setattr(x.identity, "valid_until_ns", NOW + 2000)),
        expect_refusal("family", proposal, validate_proposal,
                       lambda x: setattr(x.action, "family", "unknown")),
        expect_refusal("channel_order", proposal, validate_proposal,
                       lambda x: setattr(x.action, "channels", list(reversed(x.action.channels)))),
        expect_refusal("dimension", proposal, validate_proposal,
                       lambda x: x.action.dimensions.__setitem__(0, "length")),
        expect_refusal("length", proposal, validate_proposal,
                       lambda x: x.action.values.pop()),
        expect_refusal("nonfinite", proposal, validate_proposal,
                       lambda x: x.action.values.__setitem__(0, math.inf)),
        expect_refusal("bounds", proposal, validate_proposal,
                       lambda x: x.action.values.__setitem__(0, 2.0)),
        expect_refusal("hash", proposal, validate_proposal,
                       lambda x: setattr(x, "proposal_sha256", "bad")),
        expect_refusal("decision", decision, validate_decision,
                       lambda x: setattr(x, "decision", "execute")),
        expect_refusal("command_reason", decision, validate_decision,
                       lambda x: setattr(x, "reason", "unexpected")),
        expect_refusal("ack_reason", ack, validate_acknowledgement,
                       lambda x: setattr(x, "reason", "unexpected")),
        expect_refusal("outcome_reason", outcome, validate_outcome,
                       lambda x: setattr(x, "reason", "unexpected")),
        expect_refusal("fault_severity", fault, validate_fault_audit,
                       lambda x: setattr(x, "severity", "unknown")),
        expect_refusal("fault_dispatch", fault, validate_fault_audit,
                       lambda x: setattr(x, "dispatch_permitted", True)),
        expect_refusal("fault_latch", fault, validate_fault_audit,
                       lambda x: setattr(x, "latched", False)),
        expect_refusal("fault_authority", fault, validate_fault_audit,
                       lambda x: setattr(x, "physical_execution_authorized", True)),
    ]
    contract_refusals = []
    for name, mutate in (
        ("contract_manifest", lambda x: setattr(x, "manifest_identity", "wrong")),
        ("contract_channels", lambda x: x.channels.reverse()),
        ("contract_dimensions", lambda x: x.dimensions.__setitem__(0, "length")),
        ("contract_bounds", lambda x: x.upper_bounds.__setitem__(0, 2.0)),
        ("contract_lifetime", lambda x: setattr(x, "maximum_lifetime_ns", 999)),
        ("contract_qos", lambda x: setattr(x, "transient_local_required", False)),
        ("contract_authority", lambda x: setattr(x, "physical_execution_authorized", True)),
    ):
        candidate = copy.deepcopy(contract); mutate(candidate)
        try: validate_contract_announcement(candidate, EXPECTED)
        except SemanticRefusal as exc:
            contract_refusals.append({"name": name, "status": "pass", "fault_class": exc.fault_class})
        else: contract_refusals.append({"name": name, "status": "fail", "fault_class": "accepted"})
    refusals.extend(contract_refusals)
    duplicate_refused = False
    try:
        validate_unique((HASH_A, HASH_A), "receipt")
    except SemanticRefusal:
        duplicate_refused = True
    passed = all(case["status"] == "pass" for case in refusals) and duplicate_refused
    core = {
        "schema": "worldmodel.round629-ros2-interface-semantic-validation.v1",
        "status": "pass" if passed else "fail",
        "nominal_message_families": 8,
        "atomic_refusal_cases": len(refusals) + 1,
        "duplicate_receipt_refused": duplicate_refused,
        "refusals": refusals,
        "physical_execution_authorized": False,
    }
    core["evidence_identity"] = hashlib.sha256(canonical(core).encode()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(core, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(canonical({k: v for k, v in core.items() if k != "refusals"}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
