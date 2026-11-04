"""Actual DDS durability, lifespan, deadline, and timing-semantic probe."""

from __future__ import annotations

import argparse
import copy
import time
from pathlib import Path

import rclpy
from rclpy.duration import Duration
from rclpy.event_handler import SubscriptionEventCallbacks
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from worldmodel_msgs.msg import ContractAnnouncement, Heartbeat, StateFrame

from .live_nodes import LoggedNode
from .validation import ExpectedContract, SemanticRefusal, validate_contract_announcement, validate_heartbeat, validate_state


PROTOCOL = "round629-preregistered-2026-08-17"
EXPECTED = ExpectedContract(PROTOCOL, "manifest-qos-probe", "selection-qos-probe",
                            "round629-qos-session", "arm6_gripper", "arm-metric-v1", 1,
                            {"joint_position": ("joint_1", "joint_2")},
                            {"joint_position": ("angle", "angle")},
                            {"joint_position": ((-1.0, 1.0), (-1.0, 1.0))}, 500_000_000)


def durable_qos(lifespan_ns=None):
    kwargs = dict(history=HistoryPolicy.KEEP_LAST, depth=1,
                  reliability=ReliabilityPolicy.RELIABLE,
                  durability=DurabilityPolicy.TRANSIENT_LOCAL)
    if lifespan_ns is not None: kwargs["lifespan"] = Duration(nanoseconds=lifespan_ns)
    return QoSProfile(**kwargs)


def lifecycle_qos():
    return QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=16,
                      reliability=ReliabilityPolicy.RELIABLE,
                      durability=DurabilityPolicy.VOLATILE,
                      deadline=Duration(nanoseconds=300_000_000),
                      lifespan=Duration(nanoseconds=500_000_000))


def contract():
    value = ContractAnnouncement(protocol_identity=EXPECTED.protocol_identity,
        manifest_identity=EXPECTED.manifest_identity, selection_identity=EXPECTED.selection_identity,
        embodiment_id=EXPECTED.embodiment_id, vendor_id=EXPECTED.vendor_id,
        family="joint_position", channels=["joint_1", "joint_2"],
        dimensions=["angle", "angle"], lower_bounds=[-1.0, -1.0], upper_bounds=[1.0, 1.0],
        maximum_lifetime_ns=EXPECTED.maximum_lifetime_ns, reliable_required=True,
        transient_local_required=True, physical_execution_authorized=False)
    return value


def state(cycle, sequence, start_ns, end_ns):
    value = StateFrame()
    identity = value.identity
    identity.protocol_identity, identity.manifest_identity = EXPECTED.protocol_identity, EXPECTED.manifest_identity
    identity.selection_identity, identity.session_id = EXPECTED.selection_identity, EXPECTED.session_id
    identity.source_id, identity.embodiment_id, identity.vendor_id = "qos_publisher", EXPECTED.embodiment_id, EXPECTED.vendor_id
    identity.epoch, identity.cycle, identity.sequence = 1, cycle, sequence
    identity.monotonic_time_ns, identity.valid_until_ns = start_ns, end_ns
    identity.physical_execution_authorized = False
    value.state.family, value.state.channels = "joint_position", ["joint_1", "joint_2"]
    value.state.dimensions, value.state.values = ["angle", "angle"], [0.1, -0.1]
    value.frame_id, value.receipt_sha256 = "arm_base", f"{cycle:064x}"
    return value


def heartbeat(sequence, start_ns, end_ns, session=None):
    return Heartbeat(protocol_identity=PROTOCOL, session_id=session or EXPECTED.session_id,
                     source_id="qos_publisher", epoch=1, sequence=sequence,
                     monotonic_time_ns=start_ns, valid_until_ns=end_ns, healthy=True,
                     physical_execution_authorized=False)


class Publisher(LoggedNode):
    def __init__(self, output):
        super().__init__("qos_publisher", output)
        self.contract_pub = self.create_publisher(ContractAnnouncement, "/worldmodel/contract", durable_qos())
        self.expiry_pub = self.create_publisher(StateFrame, "/worldmodel/lifespan_probe", durable_qos(250_000_000))
        self.timing_pub = self.create_publisher(StateFrame, "/worldmodel/timing_state", lifecycle_qos())
        self.heartbeat_pub = self.create_publisher(Heartbeat, "/worldmodel/heartbeat", lifecycle_qos())
        self.started, self.fault_index = time.monotonic(), 0
        self.create_timer(0.1, self.tick)

    def tick(self):
        elapsed = time.monotonic() - self.started
        if self.events == 1 and elapsed >= 0.3:
            self.contract_pub.publish(contract()); self.record("contract_published")
            now = time.monotonic_ns(); self.expiry_pub.publish(state(900, 900, now, now + 200_000_000))
            self.record("lifespan_probe_published")
        cases = ("valid_1", "expired", "future", "excessive_lifetime", "clock_origin",
                 "duplicate_sequence", "valid_2")
        if elapsed >= 2.0 + 0.15 * self.fault_index and self.fault_index < len(cases):
            case = cases[self.fault_index]; now = time.monotonic_ns()
            if case == "valid_1": message = state(1, 1, now - 10_000_000, now + 300_000_000)
            elif case == "expired": message = state(2, 2, now - 400_000_000, now - 100_000_000)
            elif case == "future": message = state(2, 2, now + 100_000_000, now + 300_000_000)
            elif case == "excessive_lifetime": message = state(2, 2, now - 10_000_000, now + 900_000_000)
            elif case == "clock_origin": message = state(2, 2, -1, 100)
            elif case == "duplicate_sequence": message = state(2, 1, now - 10_000_000, now + 300_000_000)
            else: message = state(2, 2, now - 10_000_000, now + 300_000_000)
            self.timing_pub.publish(message); self.record("timing_case_published", case=case)
            self.fault_index += 1
            if self.fault_index == len(cases):
                valid = heartbeat(1, now - 10_000_000, now + 300_000_000)
                invalid = heartbeat(2, now - 10_000_000, now + 300_000_000, "wrong-session")
                self.heartbeat_pub.publish(valid); self.heartbeat_pub.publish(invalid)
                self.record("heartbeat_cases_published", count=2)


class Subscriber(LoggedNode):
    def __init__(self, output):
        super().__init__("qos_timing_gateway", output)
        self.last_cycle = self.last_sequence = 0
        self.create_subscription(ContractAnnouncement, "/worldmodel/contract", self.on_contract, durable_qos())
        self.create_subscription(StateFrame, "/worldmodel/lifespan_probe", self.on_lifespan, durable_qos(250_000_000))
        callbacks = SubscriptionEventCallbacks(deadline=self.on_deadline)
        self.create_subscription(StateFrame, "/worldmodel/timing_state", self.on_state,
                                 lifecycle_qos(), event_callbacks=callbacks)
        self.create_subscription(Heartbeat, "/worldmodel/heartbeat", self.on_heartbeat, lifecycle_qos())

    def on_contract(self, message):
        try: validate_contract_announcement(message, EXPECTED); self.record("late_contract_accepted")
        except SemanticRefusal as exc: self.record("contract_refused", fault_class=exc.fault_class)

    def on_lifespan(self, message):
        before = self.last_cycle
        try:
            validate_state(message, EXPECTED, time.monotonic_ns())
            self.record("lifespan_sample_accepted", cycle=message.identity.cycle)
        except SemanticRefusal as exc:
            self.record("lifespan_sample_refused", fault_class=exc.fault_class,
                        cycle_before=before, cycle_after=self.last_cycle,
                        middleware_delivered=True)

    def on_deadline(self, event): self.record("dds_deadline_missed", total_count=int(event.total_count))

    def on_state(self, message):
        before = self.last_cycle
        try:
            validate_state(message, EXPECTED, time.monotonic_ns())
            if message.identity.sequence <= self.last_sequence or message.identity.cycle <= self.last_cycle:
                raise SemanticRefusal("nonmonotonic_sequence_or_cycle")
            self.last_sequence, self.last_cycle = message.identity.sequence, message.identity.cycle
            self.record("timing_state_accepted", cycle=self.last_cycle, sequence=self.last_sequence)
        except SemanticRefusal as exc:
            self.record("timing_state_refused", fault_class=exc.fault_class,
                        cycle_before=before, cycle_after=self.last_cycle)

    def on_heartbeat(self, message):
        try:
            validate_heartbeat(message, PROTOCOL, EXPECTED.session_id, time.monotonic_ns(), EXPECTED.maximum_lifetime_ns)
            self.record("heartbeat_accepted", sequence=message.sequence)
        except SemanticRefusal as exc: self.record("heartbeat_refused", fault_class=exc.fault_class)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("role", choices=("publisher", "subscriber"))
    parser.add_argument("--output-dir", type=Path, required=True); parser.add_argument("--duration", type=float, default=8)
    args, ros_args = parser.parse_known_args(); rclpy.init(args=ros_args)
    node = Publisher(args.output_dir / "publisher.jsonl") if args.role == "publisher" else Subscriber(args.output_dir / "subscriber.jsonl")
    node.record("node_started"); deadline = time.monotonic() + args.duration
    while rclpy.ok() and time.monotonic() < deadline: rclpy.spin_once(node, timeout_sec=0.05)
    node.record("node_stopped"); node.destroy_node(); rclpy.shutdown()


if __name__ == "__main__": main()
