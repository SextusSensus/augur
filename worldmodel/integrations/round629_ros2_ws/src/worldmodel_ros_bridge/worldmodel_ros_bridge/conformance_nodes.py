"""Two-embodiment, four-vendor, eight-capability ROS 2 conformance nodes."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import rclpy
from worldmodel_msgs.msg import Acknowledgement, ActionProposal, CommandDecision, Outcome, StateFrame, TypedVector

from .live_nodes import LoggedNode, PROTOCOL, digest, qos
from .validation import ExpectedContract, SemanticRefusal, validate_acknowledgement, validate_decision, validate_outcome, validate_proposal, validate_state


DIMENSION_BY_UNIT = {"rad": "angle", "rad/s": "angular_velocity", "N*m": "torque",
                     "m": "length", "m/s": "linear_velocity"}


@dataclass(frozen=True)
class Scenario:
    embodiment_id: str
    vendor_id: str
    family: str
    channels: tuple[str, ...]
    dimensions: tuple[str, ...]
    bounds: tuple[tuple[float, float], ...]
    manifest_identity: str
    selection_identity: str

    @property
    def key(self):
        return self.embodiment_id, self.vendor_id, self.family

    def expected(self) -> ExpectedContract:
        return ExpectedContract(PROTOCOL, self.manifest_identity, self.selection_identity,
                                "round629-conformance-session", self.embodiment_id,
                                self.vendor_id, 1, {self.family: self.channels},
                                {self.family: self.dimensions}, {self.family: self.bounds},
                                2_000_000_000)


def load_scenarios(path: Path) -> list[Scenario]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    result = []
    for embodiment_id in sorted(manifest["embodiments"]):
        embodiment = manifest["embodiments"][embodiment_id]
        for vendor_name in sorted(embodiment["vendors"]):
            vendor_id = embodiment["vendors"][vendor_name]["vendor_id"]
            for capability in sorted(embodiment["capabilities"], key=lambda value: value["family"]):
                unit = capability["unit"]
                if unit not in DIMENSION_BY_UNIT:
                    raise ValueError(f"unknown unit {unit}")
                token = f"{embodiment_id}:{vendor_id}:{capability['family']}"
                selection = "selection-" + hashlib.sha256(token.encode()).hexdigest()
                bounds = tuple((-float(bound), float(bound)) for bound in capability["absolute_bounds"])
                result.append(Scenario(embodiment_id, vendor_id, capability["family"],
                                       tuple(capability["channels"]),
                                       (DIMENSION_BY_UNIT[unit],) * len(capability["channels"]),
                                       bounds, manifest["manifest_identity"], selection))
    if len(result) != 16 or len({scenario.key for scenario in result}) != 16:
        raise ValueError("expected exactly sixteen family/vendor scenarios")
    return result


def scenario_for(message, registry) -> Scenario:
    payload = next((getattr(message, name) for name in
                    ("state", "action", "command", "observed_state")
                    if hasattr(message, name)), None)
    if payload is None:
        raise SemanticRefusal("missing_typed_vector")
    key = (message.identity.embodiment_id, message.identity.vendor_id, payload.family)
    if key not in registry:
        raise SemanticRefusal("unknown_scenario")
    scenario = registry[key]
    if message.identity.selection_identity != scenario.selection_identity:
        raise SemanticRefusal("mismatched_selection_identity")
    return scenario


def fill(identity, scenario: Scenario, source: str, cycle: int, now: int):
    identity.protocol_identity = PROTOCOL
    identity.manifest_identity = scenario.manifest_identity
    identity.selection_identity = scenario.selection_identity
    identity.session_id = "round629-conformance-session"
    identity.source_id = source
    identity.embodiment_id = scenario.embodiment_id
    identity.vendor_id = scenario.vendor_id
    identity.epoch = 1
    identity.cycle = cycle
    identity.sequence = cycle
    identity.monotonic_time_ns = now
    identity.valid_until_ns = now + 2_000_000_000
    identity.physical_execution_authorized = False


def vector(scenario: Scenario, values) -> TypedVector:
    result = TypedVector()
    result.family = scenario.family
    result.channels = list(scenario.channels)
    result.dimensions = list(scenario.dimensions)
    result.values = list(values)
    return result


class Source(LoggedNode):
    def __init__(self, output, scenarios, cycles):
        super().__init__("state_source", output)
        self.scenarios, self.maximum, self.cycle = scenarios, cycles, 0
        self.publisher = self.create_publisher(StateFrame, "/worldmodel/state", qos())
        self.create_timer(0.25, self.tick)

    def tick(self):
        if self.cycle >= self.maximum:
            return
        self.cycle += 1
        scenario = self.scenarios[(self.cycle - 1) % len(self.scenarios)]
        values = [0.05 * upper for _, upper in scenario.bounds]
        receipt = digest({"cycle": self.cycle, "scenario": scenario.key, "values": values})
        message = StateFrame()
        fill(message.identity, scenario, "state_source", self.cycle, time.monotonic_ns())
        message.state = vector(scenario, values)
        message.frame_id = "canonical"
        message.receipt_sha256 = receipt
        self.publisher.publish(message)
        self.record("state_published", cycle=self.cycle, scenario=list(scenario.key),
                    receipt=receipt, values=values)


class Reasoner(LoggedNode):
    def __init__(self, output, registry):
        super().__init__("reasoning_client", output)
        self.registry = registry
        self.publisher = self.create_publisher(ActionProposal, "/worldmodel/proposal", qos())
        self.create_subscription(StateFrame, "/worldmodel/state", self.on_state, qos())

    def on_state(self, message):
        try:
            scenario = scenario_for(message, self.registry)
            validate_state(message, scenario.expected(), time.monotonic_ns())
        except SemanticRefusal as exc:
            self.record("state_refused", fault_class=exc.fault_class); return
        values = [-value for value in message.state.values]
        receipt = digest({"cycle": message.identity.cycle, "state": message.receipt_sha256, "values": values})
        proposal = ActionProposal()
        fill(proposal.identity, scenario, "reasoning_client", message.identity.cycle, time.monotonic_ns())
        proposal.action = vector(scenario, values)
        proposal.state_receipt_sha256 = message.receipt_sha256
        proposal.proposal_sha256 = receipt
        self.publisher.publish(proposal)
        self.record("proposal_published", cycle=message.identity.cycle, scenario=list(scenario.key),
                    receipt=receipt, state_receipt=message.receipt_sha256, values=values)


class Gateway(LoggedNode):
    def __init__(self, output, registry, mode):
        super().__init__("safety_gateway", output)
        self.registry, self.states, self.decisions, self.mode = registry, {}, {}, mode
        self.publisher = self.create_publisher(CommandDecision, "/worldmodel/decision", qos())
        self.create_subscription(StateFrame, "/worldmodel/state", self.on_state, qos())
        self.create_subscription(ActionProposal, "/worldmodel/proposal", self.on_proposal, qos())
        self.create_subscription(Acknowledgement, "/worldmodel/acknowledgement", self.on_ack, qos())
        self.create_subscription(Outcome, "/worldmodel/outcome", self.on_outcome, qos())

    def on_state(self, message):
        try:
            scenario = scenario_for(message, self.registry)
            validate_state(message, scenario.expected(), time.monotonic_ns())
            self.states[message.identity.cycle] = message.receipt_sha256
            self.record("state_accepted", cycle=message.identity.cycle, scenario=list(scenario.key),
                        receipt=message.receipt_sha256, values=list(message.state.values))
        except SemanticRefusal as exc: self.record("state_refused", fault_class=exc.fault_class)

    def on_proposal(self, message):
        try:
            scenario = scenario_for(message, self.registry)
            validate_proposal(message, scenario.expected(), time.monotonic_ns())
            if self.states.get(message.identity.cycle) != message.state_receipt_sha256:
                raise SemanticRefusal("state_receipt_not_current")
        except SemanticRefusal as exc: self.record("proposal_refused", fault_class=exc.fault_class); return
        receipt = digest({"cycle": message.identity.cycle, "proposal": message.proposal_sha256,
                          "mode": self.mode})
        decision = CommandDecision()
        fill(decision.identity, scenario, "safety_gateway", message.identity.cycle, time.monotonic_ns())
        decision.proposal_sha256, decision.decision_sha256 = message.proposal_sha256, receipt
        if self.mode == "active":
            decision.decision, decision.command, decision.reason = "command", message.action, ""
        else:
            decision.decision = "hold"
            decision.command.family = scenario.family
            decision.command.channels, decision.command.dimensions, decision.command.values = [], [], []
            decision.reason = "shadow_mode"
        validate_decision(decision, scenario.expected(), time.monotonic_ns())
        self.publisher.publish(decision)
        if self.mode == "active":
            self.decisions[message.identity.cycle] = receipt
            self.record("command_published", cycle=message.identity.cycle, scenario=list(scenario.key),
                        receipt=receipt, proposal_receipt=message.proposal_sha256,
                        state_receipt=message.state_receipt_sha256, values=list(message.action.values))
        else:
            self.record("hold_published", cycle=message.identity.cycle, scenario=list(scenario.key),
                        receipt=receipt, proposal_receipt=message.proposal_sha256,
                        state_receipt=message.state_receipt_sha256, reason=decision.reason,
                        channels=[], dimensions=[], values=[])

    def on_ack(self, message):
        try:
            key = next(key for key in self.registry if key[0] == message.identity.embodiment_id and key[1] == message.identity.vendor_id and self.registry[key].selection_identity == message.identity.selection_identity)
            scenario = self.registry[key]
            validate_acknowledgement(message, scenario.expected(), time.monotonic_ns())
            if self.decisions.get(message.identity.cycle) != message.decision_sha256: raise SemanticRefusal("decision_receipt_not_current")
            self.record("acknowledgement_accepted", cycle=message.identity.cycle,
                        scenario=list(scenario.key), receipt=message.device_receipt_sha256,
                        decision_receipt=message.decision_sha256)
        except (SemanticRefusal, StopIteration) as exc: self.record("acknowledgement_refused", fault_class=getattr(exc, "fault_class", "unknown_scenario"))

    def on_outcome(self, message):
        try:
            scenario = scenario_for(message, self.registry)
            validate_outcome(message, scenario.expected(), time.monotonic_ns())
            self.record("outcome_accepted", cycle=message.identity.cycle,
                        scenario=list(scenario.key), receipt=message.outcome_sha256,
                        device_receipt=message.device_receipt_sha256,
                        values=list(message.observed_state.values))
        except SemanticRefusal as exc: self.record("outcome_refused", fault_class=exc.fault_class)


class Device(LoggedNode):
    def __init__(self, output, registry, mode):
        super().__init__("virtual_device", output)
        self.registry, self.mode = registry, mode
        self.acks = self.create_publisher(Acknowledgement, "/worldmodel/acknowledgement", qos())
        self.outcomes = self.create_publisher(Outcome, "/worldmodel/outcome", qos())
        self.create_subscription(CommandDecision, "/worldmodel/decision", self.on_decision, qos())

    def on_decision(self, message):
        try:
            scenario = scenario_for(message, self.registry)
            validate_decision(message, scenario.expected(), time.monotonic_ns())
        except SemanticRefusal as exc: self.record("decision_refused", fault_class=exc.fault_class); return
        if message.decision != "command":
            self.record("hold_observed", cycle=message.identity.cycle, scenario=list(scenario.key),
                        receipt=message.decision_sha256, reason=message.reason,
                        channels=list(message.command.channels), values=list(message.command.values))
            return
        receipt = digest({"decision": message.decision_sha256, "vendor": scenario.vendor_id})
        ack = Acknowledgement(); fill(ack.identity, scenario, "virtual_device", message.identity.cycle, time.monotonic_ns())
        ack.decision_sha256, ack.device_receipt_sha256, ack.accepted, ack.reason = message.decision_sha256, receipt, True, ""
        self.acks.publish(ack)
        outcome = Outcome(); fill(outcome.identity, scenario, "virtual_device", message.identity.cycle, time.monotonic_ns())
        outcome.device_receipt_sha256, outcome.observed_state = receipt, message.command
        outcome.outcome_sha256 = digest({"device": receipt, "cycle": message.identity.cycle})
        outcome.completed, outcome.reason = True, ""
        self.outcomes.publish(outcome)
        self.record("command_executed", cycle=message.identity.cycle, scenario=list(scenario.key),
                    receipt=receipt, decision_receipt=message.decision_sha256,
                    outcome_receipt=outcome.outcome_sha256, values=list(message.command.values))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("state_source", "reasoning_client", "safety_gateway", "virtual_device"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--duration", type=float, default=20.0)
    parser.add_argument("--cycles", type=int, default=64)
    parser.add_argument("--mode", choices=("active", "shadow"), default="active")
    args, ros_args = parser.parse_known_args()
    scenarios = load_scenarios(args.manifest); registry = {value.key: value for value in scenarios}
    rclpy.init(args=ros_args)
    constructors = {"state_source": lambda: Source(args.output_dir / "state_source.jsonl", scenarios, args.cycles),
                    "reasoning_client": lambda: Reasoner(args.output_dir / "reasoning_client.jsonl", registry),
                    "safety_gateway": lambda: Gateway(args.output_dir / "safety_gateway.jsonl", registry, args.mode),
                    "virtual_device": lambda: Device(args.output_dir / "virtual_device.jsonl", registry, args.mode)}
    node = constructors[args.role](); node.record("node_started")
    deadline = time.monotonic() + args.duration
    while rclpy.ok() and time.monotonic() < deadline: rclpy.spin_once(node, timeout_sec=0.1)
    node.record("node_stopped"); node.destroy_node(); rclpy.shutdown()


if __name__ == "__main__": main()
