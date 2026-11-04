"""Live DDS semantic fault injectors and fail-closed gateway."""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path

import rclpy
from worldmodel_msgs.msg import ActionProposal, Outcome, StateFrame

from .live_nodes import LoggedNode, digest, qos
from .qos_probe import EXPECTED, state
from .validation import SemanticRefusal, validate_outcome, validate_proposal, validate_state


FAULTS = ("delay", "duplicate", "reorder", "corrupt", "oversize", "nonfinite")


def fill_base(identity, role, cycle, sequence, now):
    identity.protocol_identity, identity.manifest_identity = EXPECTED.protocol_identity, EXPECTED.manifest_identity
    identity.selection_identity, identity.session_id = EXPECTED.selection_identity, EXPECTED.session_id
    identity.source_id, identity.embodiment_id, identity.vendor_id = role, EXPECTED.embodiment_id, EXPECTED.vendor_id
    identity.epoch, identity.cycle, identity.sequence = 1, cycle, sequence
    identity.monotonic_time_ns, identity.valid_until_ns = now - 10_000_000, now + 300_000_000
    identity.physical_execution_authorized = False


def proposal(cycle, sequence, role):
    now = time.monotonic_ns(); value = ActionProposal(); fill_base(value.identity, role, cycle, sequence, now)
    value.action.family, value.action.channels = "joint_position", ["joint_1", "joint_2"]
    value.action.dimensions, value.action.values = ["angle", "angle"], [0.1, -0.1]
    value.state_receipt_sha256, value.proposal_sha256 = "a" * 64, f"{cycle:064x}"
    return value


def outcome(cycle, sequence, role):
    now = time.monotonic_ns(); value = Outcome(); fill_base(value.identity, role, cycle, sequence, now)
    value.device_receipt_sha256 = "b" * 64
    value.observed_state.family, value.observed_state.channels = "joint_position", ["joint_1", "joint_2"]
    value.observed_state.dimensions, value.observed_state.values = ["angle", "angle"], [0.1, -0.1]
    value.outcome_sha256, value.completed, value.reason = f"{cycle:064x}", True, ""
    return value


def mutate(message, fault):
    if fault == "delay":
        now = time.monotonic_ns(); message.identity.monotonic_time_ns = now - 400_000_000; message.identity.valid_until_ns = now - 100_000_000
    elif fault == "corrupt": message.identity.manifest_identity = "corrupt-manifest"
    elif fault == "oversize":
        vector = message.state if hasattr(message, "state") else message.action if hasattr(message, "action") else message.observed_state
        vector.channels = ["joint_1"] * 1024; vector.dimensions = ["angle"] * 1024; vector.values = [0.0] * 1024
    elif fault == "nonfinite":
        vector = message.state if hasattr(message, "state") else message.action if hasattr(message, "action") else message.observed_state
        vector.values[0] = math.inf
    return message


class Injector(LoggedNode):
    def __init__(self, output, role):
        super().__init__(f"{role}_fault_injector", output); self.role, self.sent = role, False
        types = {"state": (StateFrame, "/worldmodel/fault_state"),
                 "reasoner": (ActionProposal, "/worldmodel/fault_proposal"),
                 "device": (Outcome, "/worldmodel/fault_outcome")}
        message_type, topic = types[role]; self.publisher = self.create_publisher(message_type, topic, qos())
        self.started = time.monotonic(); self.create_timer(0.1, self.tick)

    def make(self, cycle, sequence):
        if self.role == "state":
            now = time.monotonic_ns(); value = state(cycle, sequence, now - 10_000_000, now + 300_000_000)
            value.identity.source_id = self.role; return value
        return proposal(cycle, sequence, self.role) if self.role == "reasoner" else outcome(cycle, sequence, self.role)

    def tick(self):
        if self.sent or time.monotonic() - self.started < 1.0: return
        seed = self.make(10, 10); self.publisher.publish(seed); self.record("seed_published", role=self.role, cycle=10)
        for index, fault in enumerate(FAULTS, start=1):
            cycle, sequence = (10, 10) if fault == "duplicate" else (9, 9) if fault == "reorder" else (10 + index, 10 + index)
            message = mutate(self.make(cycle, sequence), fault)
            message.identity.source_id = f"{self.role}-{fault}"
            self.publisher.publish(message); self.record("fault_published", role=self.role, fault=fault, cycle=cycle)
        self.sent = True


class Gateway(LoggedNode):
    def __init__(self, output):
        super().__init__("fault_gateway", output); self.last = {"state": (0, 0), "reasoner": (0, 0), "device": (0, 0)}
        self.create_subscription(StateFrame, "/worldmodel/fault_state", lambda value: self.receive("state", value), qos())
        self.create_subscription(ActionProposal, "/worldmodel/fault_proposal", lambda value: self.receive("reasoner", value), qos())
        self.create_subscription(Outcome, "/worldmodel/fault_outcome", lambda value: self.receive("device", value), qos())

    def receive(self, role, message):
        source = message.identity.source_id; fault = source.removeprefix(role + "-") if source != role else None
        before = self.last[role]
        try:
            {"state": validate_state, "reasoner": validate_proposal, "device": validate_outcome}[role](message, EXPECTED, time.monotonic_ns())
            current = (message.identity.cycle, message.identity.sequence)
            if current[0] <= before[0] or current[1] <= before[1]: raise SemanticRefusal("nonmonotonic_sequence_or_cycle")
            self.last[role] = current
            if fault is None: self.record("seed_accepted", role=role, cycle=current[0])
            else: self.record("unexpected_fault_acceptance", role=role, fault=fault, cycle=current[0])
        except SemanticRefusal as exc:
            self.record("fault_latched", role=role, fault=fault, fault_class=exc.fault_class,
                        cycle_before=before[0], cycle_after=self.last[role][0], semantic_decision="hold",
                        dispatch_permitted=False)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("role", choices=("gateway", "state", "reasoner", "device"))
    parser.add_argument("--output-dir", type=Path, required=True); parser.add_argument("--duration", type=float, default=7)
    args, ros_args = parser.parse_known_args(); rclpy.init(args=ros_args)
    node = Gateway(args.output_dir / "gateway.jsonl") if args.role == "gateway" else Injector(args.output_dir / f"{args.role}.jsonl", args.role)
    node.record("node_started"); deadline = time.monotonic() + args.duration
    while rclpy.ok() and time.monotonic() < deadline: rclpy.spin_once(node, timeout_sec=0.05)
    node.record("node_stopped"); node.destroy_node(); rclpy.shutdown()


if __name__ == "__main__": main()
