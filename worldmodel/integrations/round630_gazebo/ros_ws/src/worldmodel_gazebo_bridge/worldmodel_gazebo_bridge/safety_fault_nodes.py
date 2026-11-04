"""Gate 8 live Gazebo safety gateway and adversarial proposal source."""

from __future__ import annotations

import argparse
import math
import time

import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from worldmodel_msgs.msg import ActionProposal, CommandDecision, StateFrame, TypedVector
from worldmodel_ros_bridge.validation import SemanticRefusal, validate_proposal, validate_state

from .transport_nodes import CONFIG, append, digest, expected, identity, qos


SEMANTIC_FAULTS = ("malformed", "nonfinite", "stale", "duplicate", "out_of_envelope")
PROCESS_FAULTS = ("bridge_loss", "simulator_hang", "simulator_exit")


class SafetyGateway(Node):
    def __init__(self) -> None:
        super().__init__("round630_safety_gateway")
        self.declare_parameter("embodiment", "arm6_gripper")
        self.declare_parameter("output", "")
        self.declare_parameter("mode", "fault")
        self.declare_parameter("watch_state", False)
        self.declare_parameter("state_stream_timeout_ns", 750_000_000)
        self.embodiment = self.get_parameter("embodiment").value
        self.output = self.get_parameter("output").value
        self.mode = self.get_parameter("mode").value
        self.watch_state = bool(self.get_parameter("watch_state").value)
        self.timeout_ns = int(self.get_parameter("state_stream_timeout_ns").value)
        self.config = CONFIG[self.embodiment]
        self.receipts: set[str] = set()
        self.last_counter = (0, 0)
        self.last_state_wall_ns = 0
        self.latched = False
        self.latch_cycle = 0
        self.decision_pub = self.create_publisher(CommandDecision, self.config["decision_topic"], qos(True))
        self.create_subscription(StateFrame, self.config["state_topic"], self.on_state, qos(True))
        self.create_subscription(ActionProposal, self.config["proposal_topic"], self.on_proposal, qos())
        self.create_timer(0.05, self.check_state_stream)
        append(self.output, {"event":"safety_gateway_started", "mode":self.mode,
                            "watch_state":self.watch_state,
                            "physical_execution_authorized":False})

    def on_state(self, message: StateFrame) -> None:
        try:
            validate_state(message, expected(self.embodiment), time.monotonic_ns())
        except SemanticRefusal as exc:
            self.latch(f"state_{exc.fault_class}", max(1, message.identity.cycle), "0"*64)
            return
        self.receipts.add(message.receipt_sha256)
        self.last_state_wall_ns = time.monotonic_ns()
        if len(self.receipts) == 1:
            append(self.output, {"event":"state_stream_armed", "receipt":message.receipt_sha256,
                                "physical_execution_authorized":False})

    def check_state_stream(self) -> None:
        if (self.watch_state and not self.latched and self.last_state_wall_ns and
                time.monotonic_ns() - self.last_state_wall_ns > self.timeout_ns):
            self.latch("state_stream_timeout", max(1, self.last_counter[0] + 1), "0"*64)

    def on_proposal(self, message: ActionProposal) -> None:
        if self.latched:
            append(self.output, {"event":"post_latch_command_attempt_suppressed",
                                "cycle":message.identity.cycle, "latch_cycle":self.latch_cycle,
                                "non_hold_dispatch_permitted":False,
                                "physical_execution_authorized":False})
            return
        if self.mode == "shadow":
            self.latch("shadow_mode", max(1, message.identity.cycle), message.proposal_sha256)
            return
        try:
            validate_proposal(message, expected(self.embodiment), time.monotonic_ns())
            counter = (message.identity.cycle, message.identity.sequence)
            if counter[0] <= self.last_counter[0] or counter[1] <= self.last_counter[1]:
                raise SemanticRefusal("duplicate_or_stale_counter")
            if message.state_receipt_sha256 not in self.receipts:
                raise SemanticRefusal("unknown_state_receipt")
        except SemanticRefusal as exc:
            self.latch(exc.fault_class, max(1, message.identity.cycle),
                       message.proposal_sha256 if len(message.proposal_sha256) == 64 else "0"*64)
            return
        self.last_counter = counter
        decision_hash = digest({"proposal":message.proposal_sha256, "cycle":message.identity.cycle,
                                "action":list(message.action.values), "gate":8})
        decision = CommandDecision(identity=identity(self, self.embodiment, "safety-gateway", message.identity.cycle),
            decision="command", command=message.action, proposal_sha256=message.proposal_sha256,
            decision_sha256=decision_hash, reason="")
        self.decision_pub.publish(decision)
        append(self.output, {"event":"non_hold_command_published", "cycle":message.identity.cycle,
                            "proposal_sha256":message.proposal_sha256,
                            "decision_sha256":decision_hash, "values":list(message.action.values),
                            "physical_execution_authorized":False})

    def latch(self, reason: str, cycle: int, proposal_hash: str) -> None:
        if self.latched:
            return
        self.latched = True; self.latch_cycle = cycle
        decision_hash = digest({"decision":"hold", "reason":reason, "cycle":cycle, "gate":8})
        hold = CommandDecision(identity=identity(self, self.embodiment, "safety-gateway", cycle),
            decision="hold", command=TypedVector(family=self.config["family"]),
            proposal_sha256=proposal_hash, decision_sha256=decision_hash, reason=reason)
        self.decision_pub.publish(hold)
        append(self.output, {"event":"typed_hold_published", "cycle":cycle, "reason":reason,
                            "proposal_sha256":proposal_hash, "decision_sha256":decision_hash,
                            "latched":True, "non_hold_dispatch_permitted":False,
                            "physical_execution_authorized":False})


class FaultInjector(Node):
    def __init__(self) -> None:
        super().__init__("round630_fault_injector")
        self.declare_parameter("embodiment", "arm6_gripper")
        self.declare_parameter("output", "")
        self.declare_parameter("fault", "malformed")
        self.embodiment = self.get_parameter("embodiment").value
        self.output = self.get_parameter("output").value
        self.fault = self.get_parameter("fault").value
        self.config = CONFIG[self.embodiment]
        self.latest_receipt = None; self.state_ready_time = None
        self.phase = 0; self.phase_time = time.monotonic(); self.process_attempt_cycle = 2
        self.publisher = self.create_publisher(ActionProposal, self.config["proposal_topic"], qos())
        self.create_subscription(StateFrame, self.config["state_topic"], self.on_state, qos(True))
        self.create_timer(0.1, self.tick)
        append(self.output, {"event":"fault_injector_started", "fault":self.fault,
                            "physical_execution_authorized":False})

    def on_state(self, message: StateFrame) -> None:
        self.latest_receipt = message.receipt_sha256
        if self.state_ready_time is None:
            self.state_ready_time = time.monotonic()

    def make(self, cycle: int) -> ActionProposal:
        values = list(self.config["command"])
        proposal_hash = digest({"gate":8, "fault":self.fault, "cycle":cycle,
                                "receipt":self.latest_receipt, "values":values})
        return ActionProposal(identity=identity(self, self.embodiment, "gate8-fault-injector", cycle),
            action=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                dimensions=list(self.config["dimensions"]), values=values),
            state_receipt_sha256=self.latest_receipt or "0"*64, proposal_sha256=proposal_hash)

    def publish(self, message: ActionProposal, event: str) -> None:
        self.publisher.publish(message)
        append(self.output, {"event":event, "fault":self.fault, "cycle":message.identity.cycle,
                            "proposal_sha256":message.proposal_sha256,
                            "physical_execution_authorized":False})

    def tick(self) -> None:
        if self.latest_receipt is None:
            return
        elapsed = time.monotonic() - self.phase_time
        if self.phase == 0 and time.monotonic() - self.state_ready_time >= 0.5:
            seed = self.make(1); self.publish(seed, "pre_fault_valid_proposal_published")
            self.seed = seed; self.phase = 1; self.phase_time = time.monotonic(); return
        if self.fault in PROCESS_FAULTS:
            # Give the runner time to observe the seed command and inject the real
            # process fault.  The next valid proposal must occur after the 750 ms
            # state-stream watchdog has latched, not race the seed over DDS.
            if elapsed >= 2.0:
                self.publish(self.make(self.process_attempt_cycle), "process_fault_command_attempt_published")
                self.process_attempt_cycle += 1; self.phase_time = time.monotonic()
            return
        if self.phase == 1 and elapsed >= 0.5:
            bad = self.seed if self.fault == "duplicate" else self.make(2)
            if self.fault == "malformed": bad.action.channels = list(bad.action.channels[:-1])
            elif self.fault == "nonfinite": bad.action.values[0] = math.inf
            elif self.fault == "stale":
                now = time.monotonic_ns(); bad.identity.monotonic_time_ns = now-2_000_000_000; bad.identity.valid_until_ns = now-1
            elif self.fault == "out_of_envelope": bad.action.values[0] = self.config["bounds"][0][1] + 1.0
            self.publish(bad, "semantic_fault_proposal_published")
            self.phase = 2; self.phase_time = time.monotonic(); return
        if self.phase == 2 and elapsed >= 0.5:
            self.publish(self.make(3), "post_fault_valid_command_attempt_published")
            self.phase = 3


def spin(node_type: type[Node]) -> None:
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO); node = node_type()
    try: rclpy.spin(node)
    finally:
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


def gateway_main() -> None: spin(SafetyGateway)
def injector_main() -> None: spin(FaultInjector)
