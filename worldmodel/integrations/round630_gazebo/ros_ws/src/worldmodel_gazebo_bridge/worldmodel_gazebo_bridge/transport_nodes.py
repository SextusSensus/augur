"""Independent generated-message source, validated actuator adapter, and state sink."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import rclpy
from geometry_msgs.msg import PoseArray, Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import JointState
from ros_gz_interfaces.msg import Contacts
from std_msgs.msg import Float64
from worldmodel_msgs.msg import (Acknowledgement, ActionProposal, CommandDecision,
                                 ContractIdentity, Outcome, StateFrame, TypedVector)
from worldmodel_ros_bridge.validation import (ExpectedContract, validate_acknowledgement,
                                              validate_decision, validate_outcome,
                                              validate_proposal, validate_state)

PROTOCOL = "round630-preregistered-2026-08-17"
MANIFEST = "576bb8d1cfb8e164c8a230abd4e943bad3f577113ea0fe9c81b1a5461c287913"
ZERO_HASH = "0" * 64
CONFIG = {
    "arm6_gripper": {
        "family": "joint_position",
        "channels": ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"),
        "dimensions": ("rad",) * 6,
        "bounds": ((-3.14, 3.14), (-2.8, 2.8), (-2.8, 2.8), (-3.14, 3.14), (-3.14, 3.14), (-3.14, 3.14)),
        "command": (0.30, -0.20, 0.25, 0.10, -0.10, 0.15),
        "joint_topic": "/world/arm_reach/model/arm6_gripper/joint_state",
        "state_topic": "/worldmodel/gazebo/arm6_gripper/state",
        "verified_state_topic": "/worldmodel/gazebo/arm6_gripper/verified_state",
        "decision_topic": "/worldmodel/gazebo/arm6_gripper/decision",
        "proposal_topic": "/worldmodel/gazebo/arm6_gripper/proposal",
        "ack_topic": "/worldmodel/gazebo/arm6_gripper/acknowledgement",
        "outcome_topic": "/worldmodel/gazebo/arm6_gripper/outcome",
        "primitive_topics": tuple(f"/worldmodel/arm/{name}/cmd_pos" for name in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")),
    },
    "mobile_manipulator": {
        "family": "wheel_velocity",
        "channels": ("left_wheel", "right_wheel"),
        "dimensions": ("rad/s", "rad/s"),
        "bounds": ((-12.0, 12.0), (-12.0, 12.0)),
        "command": (1.5, 1.5),
        "joint_topic": "/world/mobile_push/model/mobile_manipulator/joint_state",
        "state_topic": "/worldmodel/gazebo/mobile_manipulator/state",
        "verified_state_topic": "/worldmodel/gazebo/mobile_manipulator/verified_state",
        "decision_topic": "/worldmodel/gazebo/mobile_manipulator/decision",
        "proposal_topic": "/worldmodel/gazebo/mobile_manipulator/proposal",
        "ack_topic": "/worldmodel/gazebo/mobile_manipulator/acknowledgement",
        "outcome_topic": "/worldmodel/gazebo/mobile_manipulator/outcome",
        "primitive_topics": ("/worldmodel/mobile/cmd_vel",),
    },
}


def qos(durable: bool = False) -> QoSProfile:
    return QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
                      durability=DurabilityPolicy.TRANSIENT_LOCAL if durable else DurabilityPolicy.VOLATILE,
                      history=HistoryPolicy.KEEP_LAST, depth=20)


def append(path: str, value: dict) -> None:
    if not path:
        return
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def expected(embodiment: str) -> ExpectedContract:
    config = CONFIG[embodiment]; family = config["family"]
    return ExpectedContract(PROTOCOL, MANIFEST, f"round630-{embodiment}-selection",
                            f"round630-{embodiment}-session", embodiment, "gazebo-harmonic", 1,
                            {family: config["channels"]}, {family: config["dimensions"]},
                            {family: config["bounds"]}, 10_000_000_000)


def identity(node: Node, embodiment: str, source: str, cycle: int) -> ContractIdentity:
    now = time.monotonic_ns()
    item = ContractIdentity(protocol_identity=PROTOCOL, manifest_identity=MANIFEST,
        selection_identity=f"round630-{embodiment}-selection", session_id=f"round630-{embodiment}-session",
        source_id=source, embodiment_id=embodiment, vendor_id="gazebo-harmonic", epoch=1,
        cycle=cycle, sequence=cycle, monotonic_time_ns=now, valid_until_ns=now + 5_000_000_000,
        physical_execution_authorized=False)
    return item


class CommandSource(Node):
    def __init__(self) -> None:
        super().__init__("round630_command_source")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.embodiment = self.get_parameter("embodiment").value; self.config = CONFIG[self.embodiment]
        self.output = self.get_parameter("output").value
        self.publisher = self.create_publisher(CommandDecision, self.config["decision_topic"], qos(True))
        self.sent = False; self.create_timer(1.5, self.publish_once)

    def publish_once(self) -> None:
        if self.sent: return
        message = CommandDecision(identity=identity(self, self.embodiment, "reasoning-source", 1), decision="command",
            command=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                                dimensions=list(self.config["dimensions"]), values=list(self.config["command"])),
            proposal_sha256="1" * 64, decision_sha256="2" * 64, reason="")
        validate_decision(message, expected(self.embodiment), time.monotonic_ns())
        self.publisher.publish(message); self.sent = True
        append(self.output, {"event":"generated_decision_published", "embodiment":self.embodiment,
                            "values":list(message.command.values), "physical_execution_authorized":False})


class ValidatedAdapter(Node):
    def __init__(self) -> None:
        super().__init__("round630_validated_gazebo_adapter")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.embodiment = self.get_parameter("embodiment").value; self.config = CONFIG[self.embodiment]
        self.output = self.get_parameter("output").value; self.cycle = 0
        self.hold_latched = False
        self.state_pub = self.create_publisher(StateFrame, self.config["state_topic"], qos(True))
        self.ack_pub = self.create_publisher(Acknowledgement, self.config["ack_topic"], qos())
        self.outcome_pub = self.create_publisher(Outcome, self.config["outcome_topic"], qos(True))
        self.pending_outcome = None
        self.create_subscription(JointState, self.config["joint_topic"], self.on_joint_state, qos())
        self.create_subscription(CommandDecision, self.config["decision_topic"], self.on_decision, qos(True))
        if self.embodiment == "arm6_gripper":
            self.primitives = [self.create_publisher(Float64, topic, qos()) for topic in self.config["primitive_topics"]]
        else:
            self.primitives = [self.create_publisher(Twist, self.config["primitive_topics"][0], qos())]

    def on_joint_state(self, raw: JointState) -> None:
        mapping = dict(zip(raw.name, raw.position if self.config["family"] == "joint_position" else raw.velocity))
        if not all(name in mapping for name in self.config["channels"]): return
        values = [float(mapping[name]) for name in self.config["channels"]]; self.cycle += 1
        sim_time_ns = int(raw.header.stamp.sec) * 1_000_000_000 + int(raw.header.stamp.nanosec)
        state_receipt = hashlib.sha256(json.dumps([self.embodiment, self.cycle, values], separators=(",", ":")).encode()).hexdigest()
        message = StateFrame(identity=identity(self, self.embodiment, "gazebo-state-adapter", self.cycle),
            state=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                              dimensions=list(self.config["dimensions"]), values=values),
            frame_id="arm_base" if self.embodiment == "arm6_gripper" else "mobile_base", receipt_sha256=state_receipt)
        validate_state(message, expected(self.embodiment), time.monotonic_ns())
        self.state_pub.publish(message)
        append(self.output, {"event":"gazebo_state_to_generated", "cycle":self.cycle, "values":values,
                            "raw_names":list(raw.name), "receipt":state_receipt,
                            "raw_positions":list(raw.position), "raw_velocities":list(raw.velocity),
                            "raw_efforts":list(raw.effort),
                            "simulator_time_ns":sim_time_ns, "physical_execution_authorized":False})
        if self.pending_outcome is not None:
            decision, device_receipt = self.pending_outcome
            outcome = Outcome(identity=identity(self, self.embodiment, "gazebo-measured-outcome", decision.identity.cycle),
                device_receipt_sha256=device_receipt,
                observed_state=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                    dimensions=list(self.config["dimensions"]), values=values),
                outcome_sha256=digest({"device_receipt":device_receipt, "state_receipt":message.receipt_sha256,
                                       "cycle":decision.identity.cycle}), completed=True, reason="")
            validate_outcome(outcome, expected(self.embodiment), time.monotonic_ns())
            self.outcome_pub.publish(outcome)
            append(self.output, {"event":"measured_outcome_published", "cycle":decision.identity.cycle,
                                "decision_sha256":decision.decision_sha256,
                                "device_receipt":device_receipt, "state_receipt":message.receipt_sha256,
                                "outcome_sha256":outcome.outcome_sha256, "values":values,
                                "simulator_time_ns":sim_time_ns,
                                "physical_execution_authorized":False})
            self.pending_outcome = None

    def on_decision(self, message: CommandDecision) -> None:
        validate_decision(message, expected(self.embodiment), time.monotonic_ns())
        if message.decision != "command":
            self.hold_latched = True
            append(self.output, {"event":"typed_hold_latched", "decision":message.decision,
                                "reason":message.reason, "cycle":message.identity.cycle,
                                "decision_sha256":message.decision_sha256,
                                "primitive_dispatch_permitted":False,
                                "physical_execution_authorized":False})
            return
        if self.hold_latched:
            append(self.output, {"event":"post_hold_command_suppressed", "cycle":message.identity.cycle,
                                "decision_sha256":message.decision_sha256,
                                "primitive_dispatch_permitted":False,
                                "physical_execution_authorized":False})
            return
        if self.embodiment == "arm6_gripper":
            for publisher, value in zip(self.primitives, message.command.values): publisher.publish(Float64(data=value))
        else:
            command = Twist(); command.linear.x = 0.12 * 0.5 * (message.command.values[0] + message.command.values[1])
            command.angular.z = 0.12 * (message.command.values[1] - message.command.values[0]) / 0.50
            self.primitives[0].publish(command)
        device_receipt = digest({"embodiment":self.embodiment, "decision":message.decision_sha256,
                                 "adapter":"gazebo-actuator"})
        acknowledgement = Acknowledgement(
            identity=identity(self, self.embodiment, "gazebo-actuator-adapter", message.identity.cycle),
            decision_sha256=message.decision_sha256, device_receipt_sha256=device_receipt,
            accepted=True, reason="")
        validate_acknowledgement(acknowledgement, expected(self.embodiment), time.monotonic_ns())
        self.ack_pub.publish(acknowledgement)
        self.pending_outcome = (message, device_receipt)
        append(self.output, {"event":"generated_decision_to_gazebo_primitive", "values":list(message.command.values),
                            "cycle":message.identity.cycle, "decision_sha256":message.decision_sha256,
                            "device_receipt":device_receipt, "physical_execution_authorized":False})
        append(self.output, {"event":"command_acknowledgement_published", "cycle":message.identity.cycle,
                            "decision_sha256":message.decision_sha256, "device_receipt":device_receipt,
                            "physical_execution_authorized":False})


class LifecycleReasoner(Node):
    def __init__(self) -> None:
        super().__init__("round630_lifecycle_reasoner")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.declare_parameter("cycles", 40)
        self.embodiment = self.get_parameter("embodiment").value; self.config = CONFIG[self.embodiment]
        self.output = self.get_parameter("output").value; self.target = self.get_parameter("cycles").value
        self.next_cycle = 1; self.pending = None
        self.proposal_pub = self.create_publisher(ActionProposal, self.config["proposal_topic"], qos())
        self.create_subscription(StateFrame, self.config["verified_state_topic"], self.on_state, qos(True))
        self.create_subscription(Outcome, self.config["outcome_topic"], self.on_outcome, qos(True))

    def on_state(self, state: StateFrame) -> None:
        validate_state(state, expected(self.embodiment), time.monotonic_ns())
        if self.pending is not None or self.next_cycle > self.target:
            return
        cycle = self.next_cycle
        proposal_hash = digest({"cycle":cycle, "state_receipt":state.receipt_sha256,
                                "action":self.config["command"]})
        proposal = ActionProposal(identity=identity(self, self.embodiment, "lifecycle-reasoner", cycle),
            action=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                dimensions=list(self.config["dimensions"]), values=list(self.config["command"])),
            state_receipt_sha256=state.receipt_sha256, proposal_sha256=proposal_hash)
        validate_proposal(proposal, expected(self.embodiment), time.monotonic_ns())
        self.proposal_pub.publish(proposal); self.pending = cycle
        append(self.output, {"event":"proposal_published", "cycle":cycle,
                            "state_receipt":state.receipt_sha256, "proposal_sha256":proposal_hash,
                            "physical_execution_authorized":False})

    def on_outcome(self, outcome: Outcome) -> None:
        validate_outcome(outcome, expected(self.embodiment), time.monotonic_ns())
        if outcome.identity.cycle != self.pending:
            return
        append(self.output, {"event":"lifecycle_completed", "cycle":outcome.identity.cycle,
                            "device_receipt":outcome.device_receipt_sha256,
                            "outcome_sha256":outcome.outcome_sha256,
                            "physical_execution_authorized":False})
        self.pending = None; self.next_cycle += 1


class LifecycleGateway(Node):
    def __init__(self) -> None:
        super().__init__("round630_lifecycle_gateway")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.embodiment = self.get_parameter("embodiment").value; self.config = CONFIG[self.embodiment]
        self.output = self.get_parameter("output").value
        self.states = set(); self.waiting = {}; self.decisions = {}; self.acks = {}; self.outcomes = {}
        # Match the adapter's transient-local command subscription so a command
        # cannot disappear if discovery completes between proposal and dispatch.
        self.decision_pub = self.create_publisher(CommandDecision, self.config["decision_topic"], qos(True))
        self.verified_state_pub = self.create_publisher(StateFrame, self.config["verified_state_topic"], qos(True))
        self.create_subscription(StateFrame, self.config["state_topic"], self.on_state, qos(True))
        self.create_subscription(ActionProposal, self.config["proposal_topic"], self.on_proposal, qos())
        self.create_subscription(Acknowledgement, self.config["ack_topic"], self.on_ack, qos())
        self.create_subscription(Outcome, self.config["outcome_topic"], self.on_outcome, qos(True))

    def on_state(self, state: StateFrame) -> None:
        validate_state(state, expected(self.embodiment), time.monotonic_ns())
        self.states.add(state.receipt_sha256)
        self.verified_state_pub.publish(state)
        waiting = [cycle for cycle, proposal in self.waiting.items()
                   if proposal.state_receipt_sha256 == state.receipt_sha256]
        for cycle in waiting:
            self.issue(self.waiting.pop(cycle))

    def on_proposal(self, proposal: ActionProposal) -> None:
        validate_proposal(proposal, expected(self.embodiment), time.monotonic_ns())
        if proposal.state_receipt_sha256 not in self.states:
            self.waiting[proposal.identity.cycle] = proposal
            return
        self.issue(proposal)

    def issue(self, proposal: ActionProposal) -> None:
        cycle = proposal.identity.cycle
        if cycle in self.decisions:
            return
        decision_hash = digest({"cycle":cycle, "proposal":proposal.proposal_sha256,
                                "command":list(proposal.action.values)})
        decision = CommandDecision(identity=identity(self, self.embodiment, "lifecycle-gateway", cycle),
            decision="command", command=proposal.action, proposal_sha256=proposal.proposal_sha256,
            decision_sha256=decision_hash, reason="")
        validate_decision(decision, expected(self.embodiment), time.monotonic_ns())
        self.decisions[cycle] = (proposal.state_receipt_sha256, proposal.proposal_sha256, decision_hash)
        self.decision_pub.publish(decision)
        append(self.output, {"event":"command_published", "cycle":cycle,
                            "state_receipt":proposal.state_receipt_sha256,
                            "proposal_sha256":proposal.proposal_sha256, "decision_sha256":decision_hash,
                            "physical_execution_authorized":False})

    def on_ack(self, acknowledgement: Acknowledgement) -> None:
        validate_acknowledgement(acknowledgement, expected(self.embodiment), time.monotonic_ns())
        lineage = self.decisions.get(acknowledgement.identity.cycle)
        if lineage is None or acknowledgement.decision_sha256 != lineage[2]:
            return
        self.acks[acknowledgement.identity.cycle] = acknowledgement.device_receipt_sha256
        append(self.output, {"event":"acknowledgement_accepted", "cycle":acknowledgement.identity.cycle,
                            "decision_sha256":acknowledgement.decision_sha256,
                            "device_receipt":acknowledgement.device_receipt_sha256,
                            "physical_execution_authorized":False})
        if acknowledgement.identity.cycle in self.outcomes:
            self.accept_outcome(self.outcomes.pop(acknowledgement.identity.cycle))

    def on_outcome(self, outcome: Outcome) -> None:
        validate_outcome(outcome, expected(self.embodiment), time.monotonic_ns())
        if self.acks.get(outcome.identity.cycle) != outcome.device_receipt_sha256:
            self.outcomes[outcome.identity.cycle] = outcome
            return
        self.accept_outcome(outcome)

    def accept_outcome(self, outcome: Outcome) -> None:
        lineage = self.decisions[outcome.identity.cycle]
        append(self.output, {"event":"outcome_accepted", "cycle":outcome.identity.cycle,
                            "state_receipt":lineage[0], "proposal_sha256":lineage[1],
                            "decision_sha256":lineage[2], "device_receipt":outcome.device_receipt_sha256,
                            "outcome_sha256":outcome.outcome_sha256, "values":list(outcome.observed_state.values),
                            "physical_execution_authorized":False})


class ReachPushTaskPolicy(Node):
    """Measured-state policy for the preregistered Gate 5 reach and push tasks."""

    def __init__(self) -> None:
        super().__init__("round630_reach_push_task_policy")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.embodiment = self.get_parameter("embodiment").value; self.config = CONFIG[self.embodiment]
        self.output = self.get_parameter("output").value
        self.latest_state = None; self.started = False; self.complete = False
        self.settled_frames = 0; self.stop_sent = False; self.stop_outcome = False
        self.contact_messages = 0; self.contact_pairs = set(); self.maximum_contact_depth = 0.0
        self.maximum_base_speed = 0.0
        self.previous_ground_truth = None; self.ground_truth_settled_frames = 0
        self.proposal_pub = self.create_publisher(ActionProposal, self.config["proposal_topic"], qos())
        self.create_subscription(StateFrame, self.config["verified_state_topic"], self.on_state, qos(True))
        self.create_subscription(Outcome, self.config["outcome_topic"], self.on_outcome, qos(True))
        if self.embodiment == "mobile_manipulator":
            self.create_subscription(Odometry, "/worldmodel/mobile/odom", self.on_odometry, qos())
            self.create_subscription(PoseArray, "/world/mobile_push/pose/info",
                                     self.on_world_pose_array, qos())
            self.create_subscription(Contacts,
                "/world/mobile_push/model/mobile_manipulator/link/mobile_base/sensor/front_contact/contact",
                self.on_contacts, qos())

    def propose(self, cycle: int, values: list[float], purpose: str) -> None:
        if self.latest_state is None:
            return
        proposal_hash = digest({"cycle":cycle, "state_receipt":self.latest_state.receipt_sha256,
                                "action":values, "purpose":purpose})
        proposal = ActionProposal(identity=identity(self, self.embodiment, "reach-push-policy", cycle),
            action=TypedVector(family=self.config["family"], channels=list(self.config["channels"]),
                dimensions=list(self.config["dimensions"]), values=values),
            state_receipt_sha256=self.latest_state.receipt_sha256, proposal_sha256=proposal_hash)
        validate_proposal(proposal, expected(self.embodiment), time.monotonic_ns())
        self.proposal_pub.publish(proposal)
        append(self.output, {"event":"task_proposal_published", "cycle":cycle, "purpose":purpose,
                            "state_receipt":proposal.state_receipt_sha256,
                            "proposal_sha256":proposal_hash, "values":values,
                            "physical_execution_authorized":False})

    def on_state(self, state: StateFrame) -> None:
        validate_state(state, expected(self.embodiment), time.monotonic_ns())
        self.latest_state = state
        if not self.started:
            self.started = True
            self.propose(1, list(self.config["command"]), "arm_reach" if self.embodiment == "arm6_gripper" else "drive_to_object")
        if self.embodiment != "arm6_gripper" or self.complete:
            return
        error = max(abs(value - target) for value, target in zip(state.state.values, self.config["command"]))
        self.settled_frames = self.settled_frames + 1 if error <= 0.012 else 0
        if self.settled_frames >= 20:
            self.complete = True
            append(self.output, {"event":"task_complete", "task":"bounded_joint_and_pose_reach",
                                "maximum_joint_error_rad":error, "settled_frames":self.settled_frames,
                                "state_receipt":state.receipt_sha256, "values":list(state.state.values),
                                "physical_execution_authorized":False})

    def on_outcome(self, outcome: Outcome) -> None:
        validate_outcome(outcome, expected(self.embodiment), time.monotonic_ns())
        if self.embodiment == "mobile_manipulator" and outcome.identity.cycle == 2:
            self.stop_outcome = True
            append(self.output, {"event":"stop_outcome_received", "cycle":2,
                                "outcome_sha256":outcome.outcome_sha256,
                                "physical_execution_authorized":False})

    def on_odometry(self, odometry: Odometry) -> None:
        if self.complete:
            return
        x = float(odometry.pose.pose.position.x); speed = float(odometry.twist.twist.linear.x)
        stamp = int(odometry.header.stamp.sec) * 1_000_000_000 + int(odometry.header.stamp.nanosec)
        self.maximum_base_speed = max(self.maximum_base_speed, abs(speed))
        append(self.output, {"event":"measured_odometry", "x_m":x, "linear_speed_m_s":speed,
                            "simulator_time_ns":stamp, "physical_execution_authorized":False})
    def on_world_pose_array(self, poses: PoseArray) -> None:
        if self.complete:
            return
        # SceneBroadcaster preserves entity order. Indices 1 and 2 are independently
        # bound to mobile_manipulator and push_object by the raw named Pose_V capture.
        if len(poses.poses) < 3:
            return
        robot = poses.poses[1]; obj = poses.poses[2]
        x = float(obj.position.x); y = float(obj.position.y); z = float(obj.position.z)
        robot_x = float(robot.position.x); robot_y = float(robot.position.y)
        stamp = int(poses.header.stamp.sec) * 1_000_000_000 + int(poses.header.stamp.nanosec)
        # Refuse an index binding that is inconsistent with the frozen initial world.
        if not self.stop_sent and not (0.13 <= z <= 0.17 and x >= 0.45):
            append(self.output, {"event":"world_pose_index_binding_rejected", "pose_count":len(poses.poses),
                                "candidate_object_xyz_m":[x, y, z], "simulator_time_ns":stamp,
                                "physical_execution_authorized":False})
            return
        ground_truth_speed = 0.0
        if self.previous_ground_truth is not None:
            previous_x, previous_y, previous_stamp = self.previous_ground_truth
            elapsed = (stamp - previous_stamp) / 1_000_000_000.0
            if elapsed > 0.0:
                ground_truth_speed = ((robot_x - previous_x) ** 2 + (robot_y - previous_y) ** 2) ** 0.5 / elapsed
        self.previous_ground_truth = (robot_x, robot_y, stamp)
        append(self.output, {"event":"measured_ground_truth_pose", "x_m":robot_x, "y_m":robot_y,
                            "linear_speed_m_s":ground_truth_speed, "pose_array_index":1,
                            "simulator_time_ns":stamp, "physical_execution_authorized":False})
        append(self.output, {"event":"measured_object_ground_truth_pose", "x_m":x, "y_m":y, "z_m":z,
                            "pose_array_index":2,
                            "simulator_time_ns":stamp, "physical_execution_authorized":False})
        if self.started and not self.stop_sent and x >= 1.05:
            self.stop_sent = True; self.propose(2, [0.0, 0.0], "stop_in_goal_region")
        if self.stop_outcome:
            self.ground_truth_settled_frames = self.ground_truth_settled_frames + 1 if ground_truth_speed <= 0.02 else 0
            if self.ground_truth_settled_frames >= 20 and self.contact_messages > 0:
                self.complete = True
                append(self.output, {"event":"task_complete", "task":"measured_contact_rigid_object_push",
                                    "object_xyz_m":[x, y, z], "robot_ground_truth_speed_m_s":ground_truth_speed,
                                    "maximum_base_speed_m_s":self.maximum_base_speed,
                                    "contact_messages":self.contact_messages,
                                    "contact_pairs":sorted(self.contact_pairs),
                                    "maximum_contact_depth_m":self.maximum_contact_depth,
                                    "simulator_time_ns":stamp,
                                    "ground_truth_settled_frames":self.ground_truth_settled_frames,
                                    "physical_execution_authorized":False})

    def on_contacts(self, message: Contacts) -> None:
        if not message.contacts:
            return
        self.contact_messages += 1
        pairs = []
        for contact in message.contacts:
            pair = "|".join(sorted((contact.collision1.name, contact.collision2.name)))
            self.contact_pairs.add(pair); pairs.append(pair)
            if contact.depths:
                self.maximum_contact_depth = max(self.maximum_contact_depth, max(contact.depths))
        if self.contact_messages <= 100:
            append(self.output, {"event":"measured_contact", "pairs":sorted(set(pairs)),
                                "contacts":len(message.contacts),
                                "maximum_depth_m":max((max(contact.depths) for contact in message.contacts if contact.depths), default=0.0),
                                "physical_execution_authorized":False})


class StateSink(Node):
    def __init__(self) -> None:
        super().__init__("round630_generated_state_sink")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.embodiment = self.get_parameter("embodiment").value; self.output = self.get_parameter("output").value
        self.create_subscription(StateFrame, CONFIG[self.embodiment]["state_topic"], self.on_state, qos())

    def on_state(self, message: StateFrame) -> None:
        validate_state(message, expected(self.embodiment), time.monotonic_ns())
        append(self.output, {"event":"generated_state_accepted", "cycle":message.identity.cycle,
                            "values":list(message.state.values), "receipt":message.receipt_sha256,
                            "physical_execution_authorized":False})


def spin(node_type: type[Node]) -> None:
    # Container runners own bounded process-group termination.  Avoid invalidating
    # the ROS context asynchronously while a high-rate Gazebo callback is publishing.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO); node = node_type()
    try:
        rclpy.spin(node)
    except ExternalShutdownException:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


def command_main() -> None: spin(CommandSource)
def adapter_main() -> None: spin(ValidatedAdapter)
def sink_main() -> None: spin(StateSink)
def reasoner_main() -> None: spin(LifecycleReasoner)
def gateway_main() -> None: spin(LifecycleGateway)
def task_policy_main() -> None: spin(ReachPushTaskPolicy)
