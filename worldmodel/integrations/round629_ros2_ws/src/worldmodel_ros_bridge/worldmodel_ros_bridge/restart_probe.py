"""Participant restart, durable-cache, rebinding, and domain-isolation probe."""
from __future__ import annotations
import argparse,time
from pathlib import Path
import rclpy
from worldmodel_msgs.msg import ContractAnnouncement,Heartbeat
from .live_nodes import LoggedNode
from .qos_probe import durable_qos,lifecycle_qos,PROTOCOL

SOURCE="restart-source"; MANIFEST="restart-manifest"; LIFETIME=400_000_000
def selection(epoch):return f"restart-selection-{epoch}"
def session(epoch):return f"restart-session-{epoch}"
def contract(epoch):return ContractAnnouncement(protocol_identity=PROTOCOL,manifest_identity=MANIFEST,selection_identity=selection(epoch),embodiment_id="arm6_gripper",vendor_id="arm-metric-v1",family="joint_position",channels=["joint_1","joint_2"],dimensions=["angle","angle"],lower_bounds=[-1.0,-1.0],upper_bounds=[1.0,1.0],maximum_lifetime_ns=LIFETIME,reliable_required=True,transient_local_required=True,physical_execution_authorized=False)
def heartbeat(epoch,source=SOURCE):
 now=time.monotonic_ns();return Heartbeat(protocol_identity=PROTOCOL,session_id=session(epoch),source_id=source,epoch=epoch,sequence=max(1,int(time.monotonic()*10)),monotonic_time_ns=now,valid_until_ns=now+LIFETIME,healthy=True,physical_execution_authorized=False)

class Gateway(LoggedNode):
 def __init__(self,output):
  super().__init__("restart_gateway",output);self.bound_epoch=0;self.last=None;self.disconnects=set()
  self.create_subscription(ContractAnnouncement,"/worldmodel/restart_contract",self.on_contract,durable_qos())
  self.create_subscription(Heartbeat,"/worldmodel/restart_heartbeat",self.on_heartbeat,lifecycle_qos());self.create_timer(.1,self.check)
 def on_contract(self,m):
  if m.protocol_identity!=PROTOCOL or m.manifest_identity!=MANIFEST or m.physical_execution_authorized:self.record("contract_refused",selection=m.selection_identity);return
  try:epoch=int(m.selection_identity.rsplit("-",1)[1])
  except Exception:self.record("contract_refused",selection=m.selection_identity);return
  if epoch<=self.bound_epoch:self.record("stale_contract_refused",epoch=epoch,bound_epoch=self.bound_epoch);return
  self.bound_epoch=epoch;self.last=None;self.record("fresh_contract_bound",epoch=epoch)
 def on_heartbeat(self,m):
  if m.source_id!=SOURCE:self.record("alien_heartbeat_seen",source=m.source_id);return
  if m.epoch!=self.bound_epoch or m.session_id!=session(self.bound_epoch):self.record("heartbeat_refused_unbound",epoch=m.epoch,bound_epoch=self.bound_epoch);return
  now=time.monotonic_ns()
  if m.physical_execution_authorized or now>m.valid_until_ns:self.record("heartbeat_refused_invalid",epoch=m.epoch);return
  self.last=now;self.record("heartbeat_accepted",epoch=m.epoch)
 def check(self):
  if self.last and self.bound_epoch not in self.disconnects and time.monotonic_ns()-self.last>700_000_000:
   self.disconnects.add(self.bound_epoch);self.record("participant_loss_latched",epoch=self.bound_epoch,semantic_decision="hold",dispatch_permitted=False)

class Publisher(LoggedNode):
 def __init__(self,output,epoch,alien=False):
  super().__init__("alien_publisher" if alien else f"restart_publisher_{epoch}",output);self.epoch,self.alien=epoch,alien;self.started=time.monotonic();self.contract_sent=False;self.replay_sent=False
  self.contract_pub=self.create_publisher(ContractAnnouncement,"/worldmodel/restart_contract",durable_qos());self.hb_pub=self.create_publisher(Heartbeat,"/worldmodel/restart_heartbeat",lifecycle_qos());self.create_timer(.1,self.tick)
 def tick(self):
  elapsed=time.monotonic()-self.started
  if self.alien:self.hb_pub.publish(heartbeat(99,"alien-source"));return
  if self.epoch==1 and not self.contract_sent:
   self.contract_pub.publish(contract(1));self.contract_sent=True;self.record("contract_published",epoch=1)
  if self.epoch==2 and elapsed<.6:
   self.hb_pub.publish(heartbeat(2));return
  if self.epoch==2 and not self.contract_sent:
   self.contract_pub.publish(contract(2));self.contract_sent=True;self.record("contract_published",epoch=2)
  if self.epoch==2 and self.contract_sent and not self.replay_sent and elapsed>.9:
   self.hb_pub.publish(heartbeat(1));self.replay_sent=True;self.record("stale_epoch_replay_published",epoch=1)
  self.hb_pub.publish(heartbeat(self.epoch))

class LateProbe(LoggedNode):
 def __init__(self,output):
  super().__init__("stale_cache_late_probe",output);self.received=0
  self.create_subscription(ContractAnnouncement,"/worldmodel/restart_contract",self.on_contract,durable_qos())
 def on_contract(self,m):self.received+=1;self.record("stale_contract_delivered",selection=m.selection_identity)

def main():
 p=argparse.ArgumentParser();p.add_argument("role",choices=("gateway","publisher","late_probe","alien"));p.add_argument("--epoch",type=int,default=1);p.add_argument("--output-dir",type=Path,required=True);p.add_argument("--duration",type=float,default=4);a,ros=p.parse_known_args();rclpy.init(args=ros)
 if a.role=="gateway":node=Gateway(a.output_dir/"gateway.jsonl")
 elif a.role=="late_probe":node=LateProbe(a.output_dir/"late_probe.jsonl")
 elif a.role=="alien":node=Publisher(a.output_dir/"alien.jsonl",99,True)
 else:node=Publisher(a.output_dir/f"epoch{a.epoch}.jsonl",a.epoch)
 node.record("node_started");deadline=time.monotonic()+a.duration
 while rclpy.ok() and time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.05)
 if isinstance(node,LateProbe):node.record("late_probe_complete",contracts_received=node.received)
 node.record("node_stopped");node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
