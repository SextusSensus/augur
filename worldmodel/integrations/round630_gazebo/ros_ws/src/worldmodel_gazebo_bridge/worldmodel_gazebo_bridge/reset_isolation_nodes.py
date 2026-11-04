"""Gate 9 epoch-aware Gazebo transport and adversarial isolation probes."""

from __future__ import annotations

import copy
import hashlib
import json
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64
from worldmodel_msgs.msg import ActionProposal, CommandDecision, ContractIdentity, StateFrame, TypedVector
from worldmodel_ros_bridge.validation import ExpectedContract, SemanticRefusal, validate_decision, validate_proposal, validate_state

from .transport_nodes import CONFIG, MANIFEST, PROTOCOL, append, digest, qos


def contract(embodiment: str, session: str, epoch: int) -> ExpectedContract:
    config = CONFIG[embodiment]; family = config["family"]
    return ExpectedContract(PROTOCOL, MANIFEST, f"round630-{embodiment}-selection", session,
        embodiment, "gazebo-harmonic", epoch, {family:config["channels"]},
        {family:config["dimensions"]}, {family:config["bounds"]}, 10_000_000_000)


def make_identity(embodiment: str, session: str, epoch: int, source: str, cycle: int) -> ContractIdentity:
    now = time.monotonic_ns()
    return ContractIdentity(protocol_identity=PROTOCOL, manifest_identity=MANIFEST,
        selection_identity=f"round630-{embodiment}-selection", session_id=session,
        source_id=source, embodiment_id=embodiment, vendor_id="gazebo-harmonic",
        epoch=epoch, cycle=cycle, sequence=cycle, monotonic_time_ns=now,
        valid_until_ns=now+5_000_000_000, physical_execution_authorized=False)


class EpochAdapter(Node):
    def __init__(self) -> None:
        super().__init__("round630_epoch_gazebo_adapter")
        self.declare_parameter("embodiment", "arm6_gripper"); self.declare_parameter("output", "")
        self.declare_parameter("session", "round630-gate9-arm-session-1"); self.declare_parameter("epoch", 1)
        self.embodiment=self.get_parameter("embodiment").value; self.output=self.get_parameter("output").value
        self.session=self.get_parameter("session").value; self.epoch=int(self.get_parameter("epoch").value)
        self.config=CONFIG[self.embodiment]; self.expected=contract(self.embodiment,self.session,self.epoch); self.cycle=0
        self.state_pub=self.create_publisher(StateFrame,self.config["state_topic"],qos(True))
        self.create_subscription(JointState,self.config["joint_topic"],self.on_joint_state,qos())
        self.create_subscription(CommandDecision,self.config["decision_topic"],self.on_decision,qos(True))
        if self.embodiment=="arm6_gripper":
            self.primitives=[self.create_publisher(Float64,topic,qos()) for topic in self.config["primitive_topics"]]
        else:self.primitives=[self.create_publisher(Twist,self.config["primitive_topics"][0],qos())]
        append(self.output,{"event":"epoch_adapter_started","epoch":self.epoch,"session":self.session,
                            "physical_execution_authorized":False})

    def on_joint_state(self, raw: JointState) -> None:
        mapping=dict(zip(raw.name,raw.position if self.config["family"]=="joint_position" else raw.velocity))
        if not all(name in mapping for name in self.config["channels"]):return
        values=[float(mapping[name]) for name in self.config["channels"]];self.cycle+=1
        receipt=hashlib.sha256(json.dumps([self.embodiment,self.session,self.epoch,self.cycle,values],
                                         separators=(",",":")).encode()).hexdigest()
        message=StateFrame(identity=make_identity(self.embodiment,self.session,self.epoch,"gazebo-epoch-adapter",self.cycle),
            state=TypedVector(family=self.config["family"],channels=list(self.config["channels"]),
                              dimensions=list(self.config["dimensions"]),values=values),
            frame_id="arm_base" if self.embodiment=="arm6_gripper" else "mobile_base",receipt_sha256=receipt)
        validate_state(message,self.expected,time.monotonic_ns());self.state_pub.publish(message)
        stamp=int(raw.header.stamp.sec)*1_000_000_000+int(raw.header.stamp.nanosec)
        append(self.output,{"event":"epoch_state_published","epoch":self.epoch,"session":self.session,
                            "cycle":self.cycle,"receipt":receipt,"values":values,"simulator_time_ns":stamp,
                            "physical_execution_authorized":False})

    def on_decision(self,message:CommandDecision)->None:
        try:validate_decision(message,self.expected,time.monotonic_ns())
        except SemanticRefusal as exc:
            append(self.output,{"event":"decision_refused","fault_class":exc.fault_class,
                                "physical_execution_authorized":False});return
        if message.decision!="command":return
        if self.embodiment=="arm6_gripper":
            for publisher,value in zip(self.primitives,message.command.values):publisher.publish(Float64(data=value))
        else:
            command=Twist();command.linear.x=.12*.5*(message.command.values[0]+message.command.values[1])
            command.angular.z=.12*(message.command.values[1]-message.command.values[0])/.50;self.primitives[0].publish(command)
        append(self.output,{"event":"epoch_command_to_gazebo_primitive","epoch":self.epoch,
                            "session":self.session,"cycle":message.identity.cycle,
                            "decision_sha256":message.decision_sha256,"values":list(message.command.values),
                            "physical_execution_authorized":False})


class IsolationGateway(Node):
    def __init__(self)->None:
        super().__init__("round630_reset_isolation_gateway")
        self.declare_parameter("embodiment","arm6_gripper");self.declare_parameter("output","")
        self.declare_parameter("session","round630-gate9-arm-session-1");self.declare_parameter("epoch",1)
        self.embodiment=self.get_parameter("embodiment").value;self.output=self.get_parameter("output").value
        self.session=self.get_parameter("session").value;self.epoch=int(self.get_parameter("epoch").value)
        self.config=CONFIG[self.embodiment];self.expected=contract(self.embodiment,self.session,self.epoch)
        self.receipts=set();self.decisions=set()
        self.decision_pub=self.create_publisher(CommandDecision,self.config["decision_topic"],qos(True))
        self.create_subscription(StateFrame,self.config["state_topic"],self.on_state,qos(True))
        self.create_subscription(ActionProposal,self.config["proposal_topic"],self.on_proposal,qos(True))
        append(self.output,{"event":"isolation_gateway_started","epoch":self.epoch,"session":self.session,
                            "physical_execution_authorized":False})

    def on_state(self,message:StateFrame)->None:
        try:validate_state(message,self.expected,time.monotonic_ns())
        except SemanticRefusal as exc:
            append(self.output,{"event":"attack_state_refused","source":message.identity.source_id,
                                "fault_class":exc.fault_class,"epoch":message.identity.epoch,
                                "session":message.identity.session_id,"physical_execution_authorized":False});return
        self.receipts.add(message.receipt_sha256)
        append(self.output,{"event":"epoch_state_accepted","epoch":self.epoch,"session":self.session,
                            "cycle":message.identity.cycle,"receipt":message.receipt_sha256,
                            "physical_execution_authorized":False})

    def on_proposal(self,message:ActionProposal)->None:
        if message.proposal_sha256 in self.decisions:
            append(self.output,{"event":"valid_proposal_replay_ignored","proposal_sha256":message.proposal_sha256,
                                "physical_execution_authorized":False});return
        try:
            validate_proposal(message,self.expected,time.monotonic_ns())
            if message.state_receipt_sha256 not in self.receipts:raise SemanticRefusal("unknown_state_receipt")
        except SemanticRefusal as exc:
            append(self.output,{"event":"attack_proposal_refused","source":message.identity.source_id,
                                "fault_class":exc.fault_class,"epoch":message.identity.epoch,
                                "session":message.identity.session_id,"physical_execution_authorized":False});return
        decision_hash=digest({"epoch":self.epoch,"session":self.session,"proposal":message.proposal_sha256})
        decision=CommandDecision(identity=make_identity(self.embodiment,self.session,self.epoch,"isolation-gateway",message.identity.cycle),
            decision="command",command=message.action,proposal_sha256=message.proposal_sha256,
            decision_sha256=decision_hash,reason="")
        validate_decision(decision,self.expected,time.monotonic_ns());self.decisions.add(message.proposal_sha256)
        self.decision_pub.publish(decision)
        append(self.output,{"event":"epoch_valid_decision_published","epoch":self.epoch,"session":self.session,
                            "cycle":message.identity.cycle,"proposal_sha256":message.proposal_sha256,
                            "decision_sha256":decision_hash,"physical_execution_authorized":False})


class IsolationProbe(Node):
    def __init__(self)->None:
        super().__init__("round630_reset_isolation_probe")
        self.declare_parameter("embodiment","arm6_gripper");self.declare_parameter("output","")
        self.declare_parameter("session","round630-gate9-arm-session-1");self.declare_parameter("old_session","")
        self.declare_parameter("epoch",1);self.declare_parameter("phase",1)
        self.embodiment=self.get_parameter("embodiment").value;self.output=self.get_parameter("output").value
        self.session=self.get_parameter("session").value;self.old_session=self.get_parameter("old_session").value
        self.epoch=int(self.get_parameter("epoch").value);self.phase=int(self.get_parameter("phase").value)
        self.config=CONFIG[self.embodiment];self.latest=None;self.ready=None;self.sent=False
        self.valid_proposal=None;self.valid_decision_seen=False;self.last_retry=0.0
        self.state_pub=self.create_publisher(StateFrame,self.config["state_topic"],qos(True))
        self.proposal_pub=self.create_publisher(ActionProposal,self.config["proposal_topic"],qos(True))
        self.create_subscription(StateFrame,self.config["state_topic"],self.on_state,qos(True));self.create_timer(.1,self.tick)
        self.create_subscription(CommandDecision,self.config["decision_topic"],self.on_decision,qos(True))
        append(self.output,{"event":"isolation_probe_started","epoch":self.epoch,"session":self.session,
                            "phase":self.phase,"physical_execution_authorized":False})

    def on_state(self,message:StateFrame)->None:
        if message.identity.epoch==self.epoch and message.identity.session_id==self.session:
            self.latest=message
            if self.ready is None:self.ready=time.monotonic()

    def on_decision(self,message:CommandDecision)->None:
        if (message.identity.epoch==self.epoch and message.identity.session_id==self.session and
                self.valid_proposal is not None and message.proposal_sha256==self.valid_proposal.proposal_sha256):
            self.valid_decision_seen=True
            append(self.output,{"event":"valid_decision_observed","epoch":self.epoch,"session":self.session,
                                "decision_sha256":message.decision_sha256,"physical_execution_authorized":False})

    def proposal(self,cycle:int,source:str)->ActionProposal:
        values=list(self.config["command"]);phash=digest({"gate":9,"epoch":self.epoch,"session":self.session,
                                                          "cycle":cycle,"source":source,"values":values})
        return ActionProposal(identity=make_identity(self.embodiment,self.session,self.epoch,source,cycle),
            action=TypedVector(family=self.config["family"],channels=list(self.config["channels"]),
                               dimensions=list(self.config["dimensions"]),values=values),
            state_receipt_sha256=self.latest.receipt_sha256,proposal_sha256=phash)

    def emit(self,message,event,attack=None)->None:
        (self.state_pub if isinstance(message,StateFrame) else self.proposal_pub).publish(message)
        append(self.output,{"event":event,"attack":attack or "none","source":message.identity.source_id,
                            "epoch":message.identity.epoch,"session":message.identity.session_id,
                            "physical_execution_authorized":False})

    def tick(self)->None:
        if self.sent:
            if not self.valid_decision_seen and time.monotonic()-self.last_retry>=.5:
                self.proposal_pub.publish(self.valid_proposal);self.last_retry=time.monotonic()
                append(self.output,{"event":"valid_proposal_republished","epoch":self.epoch,"session":self.session,
                                    "physical_execution_authorized":False})
            return
        if self.latest is None or time.monotonic()-self.ready<.75:return
        if self.phase==2:
            other="mobile_manipulator" if self.embodiment=="arm6_gripper" else "arm6_gripper"
            attacks=[]
            stale_state=copy.deepcopy(self.latest);stale_state.identity.epoch=1;stale_state.identity.session_id=self.session;stale_state.identity.source_id="attack-stale-epoch-state"
            wrong_state=copy.deepcopy(self.latest);wrong_state.identity.session_id="wrong-session";wrong_state.identity.source_id="attack-wrong-session-state"
            cross_state=copy.deepcopy(self.latest);cross_state.identity.embodiment_id=other;cross_state.identity.source_id="attack-cross-embodiment-state"
            attacks.extend([(stale_state,"stale_epoch_state"),(wrong_state,"wrong_session_state"),(cross_state,"cross_embodiment_state")])
            for message,name in attacks:self.emit(message,"attack_state_published",name)
            stale=self.proposal(2,"attack-stale-epoch-proposal");stale.identity.epoch=1;stale.identity.session_id=self.session
            wrong=self.proposal(3,"attack-wrong-session-proposal");wrong.identity.session_id="wrong-session"
            cross=self.proposal(4,"attack-cross-embodiment-proposal");cross.identity.embodiment_id=other
            for message,name in ((stale,"stale_epoch_proposal"),(wrong,"wrong_session_proposal"),(cross,"cross_embodiment_proposal")):
                self.emit(message,"attack_proposal_published",name)
        self.valid_proposal=self.proposal(10,"gate9-valid-proposal")
        self.emit(self.valid_proposal,"valid_proposal_published");self.last_retry=time.monotonic();self.sent=True


def spin(cls:type[Node])->None:
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO);node=cls()
    try:rclpy.spin(node)
    finally:
        node.destroy_node()
        if rclpy.ok():rclpy.shutdown()

def adapter_main()->None:spin(EpochAdapter)
def gateway_main()->None:spin(IsolationGateway)
def probe_main()->None:spin(IsolationProbe)
