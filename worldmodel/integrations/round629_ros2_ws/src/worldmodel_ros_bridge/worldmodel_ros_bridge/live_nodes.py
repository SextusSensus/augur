"""Four independently executing ROS 2 nodes for the Round 629 live-graph proof."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from worldmodel_msgs.msg import Acknowledgement, ActionProposal, CommandDecision, Outcome, StateFrame, TypedVector

from .validation import ExpectedContract, SemanticRefusal, validate_acknowledgement, validate_decision, validate_outcome, validate_proposal, validate_state


PROTOCOL = "round629-preregistered-2026-08-17"
MANIFEST = "576bb8d1cfb8e164c8a230abd4e943bad3f577113ea0fe9c81b1a5461c287913"
SELECTION = "round629-live-selection-arm6"
SESSION = "round629-live-session-1"
CHANNELS = ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")
DIMENSIONS = ("angle",) * 6
BOUNDS = ((-3.14, 3.14), (-2.8, 2.8), (-2.8, 2.8), (-3.14, 3.14), (-3.14, 3.14), (-3.14, 3.14))
EXPECTED = ExpectedContract(PROTOCOL, MANIFEST, SELECTION, SESSION, "arm6_gripper", "arm-metric-v1", 1,
                            {"joint_position": CHANNELS}, {"joint_position": DIMENSIONS},
                            {"joint_position": BOUNDS}, 2_000_000_000)


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def qos() -> QoSProfile:
    return QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=16,
                      reliability=ReliabilityPolicy.RELIABLE,
                      durability=DurabilityPolicy.VOLATILE)


def typed(values) -> TypedVector:
    result = TypedVector()
    result.family = "joint_position"
    result.channels = list(CHANNELS)
    result.dimensions = list(DIMENSIONS)
    result.values = list(values)
    return result


def fill_identity(target, source_id: str, cycle: int, sequence: int, now: int) -> None:
    target.protocol_identity = PROTOCOL
    target.manifest_identity = MANIFEST
    target.selection_identity = SELECTION
    target.session_id = SESSION
    target.source_id = source_id
    target.embodiment_id = "arm6_gripper"
    target.vendor_id = "arm-metric-v1"
    target.epoch = 1
    target.cycle = cycle
    target.sequence = sequence
    target.monotonic_time_ns = now
    target.valid_until_ns = now + 2_000_000_000
    target.physical_execution_authorized = False


class LoggedNode(Node):
    def __init__(self, name: str, output: Path):
        super().__init__(name)
        self.output = output
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.events = 0

    def record(self, event: str, **fields) -> None:
        row = {"node": self.get_name(), "event": event, "index": self.events,
               "physical_execution_authorized": False, **fields}
        with self.output.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
        self.events += 1


class StateSource(LoggedNode):
    def __init__(self, output: Path):
        super().__init__("state_source", output)
        self.publisher = self.create_publisher(StateFrame, "/worldmodel/state", qos())
        self.cycle = 0
        self.create_timer(0.5, self.publish_state)

    def publish_state(self):
        self.cycle += 1
        now = time.monotonic_ns()
        values = [0.01 * self.cycle * (index + 1) for index in range(6)]
        receipt = digest({"cycle": self.cycle, "values": values, "source": "state_source"})
        message = StateFrame()
        fill_identity(message.identity, "state_source", self.cycle, self.cycle, now)
        message.state = typed(values)
        message.frame_id = "arm_base"
        message.receipt_sha256 = receipt
        self.publisher.publish(message)
        self.record("state_published", cycle=self.cycle, receipt=receipt)


class ReasoningClient(LoggedNode):
    def __init__(self, output: Path):
        super().__init__("reasoning_client", output)
        self.publisher = self.create_publisher(ActionProposal, "/worldmodel/proposal", qos())
        self.create_subscription(StateFrame, "/worldmodel/state", self.on_state, qos())

    def on_state(self, state):
        try:
            validate_state(state, EXPECTED, time.monotonic_ns())
        except SemanticRefusal as exc:
            self.record("state_refused", fault_class=exc.fault_class)
            return
        now = time.monotonic_ns()
        values = [max(-0.2, min(0.2, -value)) for value in state.state.values]
        proposal_hash = digest({"cycle": state.identity.cycle, "state": state.receipt_sha256, "values": values})
        message = ActionProposal()
        fill_identity(message.identity, "reasoning_client", state.identity.cycle, state.identity.sequence, now)
        message.action = typed(values)
        message.state_receipt_sha256 = state.receipt_sha256
        message.proposal_sha256 = proposal_hash
        self.publisher.publish(message)
        self.record("proposal_published", cycle=state.identity.cycle, receipt=proposal_hash)


class SafetyGateway(LoggedNode):
    def __init__(self, output: Path):
        super().__init__("safety_gateway", output)
        self.states = {}
        self.decisions = {}
        self.publisher = self.create_publisher(CommandDecision, "/worldmodel/decision", qos())
        self.create_subscription(StateFrame, "/worldmodel/state", self.on_state, qos())
        self.create_subscription(ActionProposal, "/worldmodel/proposal", self.on_proposal, qos())
        self.create_subscription(Acknowledgement, "/worldmodel/acknowledgement", self.on_ack, qos())
        self.create_subscription(Outcome, "/worldmodel/outcome", self.on_outcome, qos())

    def on_state(self, message):
        try:
            validate_state(message, EXPECTED, time.monotonic_ns())
            self.states[message.identity.cycle] = message.receipt_sha256
            self.record("state_accepted", cycle=message.identity.cycle, receipt=message.receipt_sha256)
        except SemanticRefusal as exc:
            self.record("state_refused", fault_class=exc.fault_class)

    def on_proposal(self, proposal):
        try:
            validate_proposal(proposal, EXPECTED, time.monotonic_ns())
            if self.states.get(proposal.identity.cycle) != proposal.state_receipt_sha256:
                raise SemanticRefusal("state_receipt_not_current")
        except SemanticRefusal as exc:
            self.record("proposal_refused", fault_class=exc.fault_class)
            return
        now = time.monotonic_ns()
        decision_hash = digest({"cycle": proposal.identity.cycle, "proposal": proposal.proposal_sha256,
                                "values": list(proposal.action.values)})
        decision = CommandDecision()
        fill_identity(decision.identity, "safety_gateway", proposal.identity.cycle,
                      proposal.identity.sequence, now)
        decision.decision = "command"
        decision.command = proposal.action
        decision.proposal_sha256 = proposal.proposal_sha256
        decision.decision_sha256 = decision_hash
        decision.reason = ""
        validate_decision(decision, EXPECTED, now)
        self.decisions[proposal.identity.cycle] = decision_hash
        self.publisher.publish(decision)
        self.record("command_published", cycle=proposal.identity.cycle, receipt=decision_hash)

    def on_ack(self, message):
        try:
            validate_acknowledgement(message, EXPECTED, time.monotonic_ns())
            if self.decisions.get(message.identity.cycle) != message.decision_sha256:
                raise SemanticRefusal("decision_receipt_not_current")
            self.record("acknowledgement_accepted", cycle=message.identity.cycle,
                        receipt=message.device_receipt_sha256)
        except SemanticRefusal as exc:
            self.record("acknowledgement_refused", fault_class=exc.fault_class)

    def on_outcome(self, message):
        try:
            validate_outcome(message, EXPECTED, time.monotonic_ns())
            self.record("outcome_accepted", cycle=message.identity.cycle,
                        receipt=message.outcome_sha256)
        except SemanticRefusal as exc:
            self.record("outcome_refused", fault_class=exc.fault_class)


class VirtualDevice(LoggedNode):
    def __init__(self, output: Path):
        super().__init__("virtual_device", output)
        self.ack_publisher = self.create_publisher(Acknowledgement, "/worldmodel/acknowledgement", qos())
        self.outcome_publisher = self.create_publisher(Outcome, "/worldmodel/outcome", qos())
        self.create_subscription(CommandDecision, "/worldmodel/decision", self.on_decision, qos())

    def on_decision(self, decision):
        try:
            validate_decision(decision, EXPECTED, time.monotonic_ns())
        except SemanticRefusal as exc:
            self.record("decision_refused", fault_class=exc.fault_class)
            return
        now = time.monotonic_ns()
        device_receipt = digest({"decision": decision.decision_sha256, "device": "virtual_device"})
        ack = Acknowledgement()
        fill_identity(ack.identity, "virtual_device", decision.identity.cycle, decision.identity.sequence, now)
        ack.decision_sha256 = decision.decision_sha256
        ack.device_receipt_sha256 = device_receipt
        ack.accepted = True
        ack.reason = ""
        self.ack_publisher.publish(ack)
        outcome = Outcome()
        fill_identity(outcome.identity, "virtual_device", decision.identity.cycle,
                      decision.identity.sequence, time.monotonic_ns())
        outcome.device_receipt_sha256 = device_receipt
        outcome.observed_state = decision.command
        outcome.outcome_sha256 = digest({"device": device_receipt, "cycle": decision.identity.cycle})
        outcome.completed = True
        outcome.reason = ""
        self.outcome_publisher.publish(outcome)
        self.record("command_executed", cycle=decision.identity.cycle, receipt=device_receipt)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("state_source", "reasoning_client", "safety_gateway", "virtual_device"))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--duration", type=float, default=8.0)
    args, ros_args = parser.parse_known_args()
    rclpy.init(args=ros_args)
    classes = {"state_source": StateSource, "reasoning_client": ReasoningClient,
               "safety_gateway": SafetyGateway, "virtual_device": VirtualDevice}
    node = classes[args.role](args.output_dir / f"{args.role}.jsonl")
    node.record("node_started", pid=os.getpid())
    deadline = time.monotonic() + args.duration
    while rclpy.ok() and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
    node.record("node_stopped")
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
