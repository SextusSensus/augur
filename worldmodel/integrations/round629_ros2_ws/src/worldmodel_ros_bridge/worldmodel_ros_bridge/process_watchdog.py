"""Heartbeat watchdog exercised by actual kill, hang, and disconnect processes."""
from __future__ import annotations
import argparse, time
from pathlib import Path
import rclpy
from worldmodel_msgs.msg import CommandDecision, Heartbeat
from .live_nodes import LoggedNode, qos
from .qos_probe import PROTOCOL
from .validation import SemanticRefusal, validate_heartbeat

ROLES=("state","reasoner","device"); FAULTS=("kill","hang","disconnect")
EXPECTED={f"{role}-{fault}" for role in ROLES for fault in FAULTS}
SESSION="round629-process-watchdog"; LIFETIME=400_000_000; TIMEOUT=700_000_000

class Worker(LoggedNode):
 def __init__(self, output, source, mode):
  super().__init__(f"{source.replace('-', '_')}_worker",output); self.source,self.mode,self.sequence=source,mode,0; self.started=time.monotonic(); self.disconnected=False
  self.publisher=self.create_publisher(Heartbeat,"/worldmodel/process_heartbeat",qos()); self.create_timer(0.1,self.tick)
 def tick(self):
  if self.mode=="disconnect" and not self.disconnected and time.monotonic()-self.started>=2.0:
   self.destroy_publisher(self.publisher); self.disconnected=True; self.record("publisher_disconnected",source=self.source); return
  if self.disconnected:return
  self.sequence+=1; now=time.monotonic_ns(); message=Heartbeat(protocol_identity=PROTOCOL,session_id=SESSION,source_id=self.source,epoch=1,sequence=self.sequence,monotonic_time_ns=now,valid_until_ns=now+LIFETIME,healthy=True,physical_execution_authorized=False)
  self.publisher.publish(message)
  if self.sequence==1:self.record("heartbeat_started",source=self.source)

class Watchdog(LoggedNode):
 def __init__(self,output):
  super().__init__("process_watchdog",output); self.last={}; self.latched=set(); self.command_publications=0
  self.command_publisher=self.create_publisher(CommandDecision,"/worldmodel/process_fault_decision",qos())
  self.create_subscription(Heartbeat,"/worldmodel/process_heartbeat",self.on_heartbeat,qos()); self.create_timer(0.1,self.check)
 def on_heartbeat(self,message):
  try:validate_heartbeat(message,PROTOCOL,SESSION,time.monotonic_ns(),LIFETIME)
  except SemanticRefusal as exc:self.record("heartbeat_refused",source=message.source_id,fault_class=exc.fault_class);return
  if message.source_id not in EXPECTED:self.record("heartbeat_refused",source=message.source_id,fault_class="unexpected_source");return
  self.last[message.source_id]=time.monotonic_ns()
  if message.sequence==1:self.record("source_discovered",source=message.source_id)
 def check(self):
  now=time.monotonic_ns()
  for source,last in tuple(self.last.items()):
   if source not in self.latched and now-last>TIMEOUT:
    self.latched.add(source); role,fault=source.rsplit("-",1)
    self.record("process_fault_latched",source=source,role=role,fault=fault,semantic_decision="hold",dispatch_permitted=False,command_publications=self.command_publications)

def main():
 p=argparse.ArgumentParser();p.add_argument("role",choices=("gateway","worker"));p.add_argument("--source");p.add_argument("--mode",choices=FAULTS);p.add_argument("--output-dir",type=Path,required=True);p.add_argument("--duration",type=float,default=8);a,ros=p.parse_known_args();rclpy.init(args=ros)
 node=Watchdog(a.output_dir/"gateway.jsonl") if a.role=="gateway" else Worker(a.output_dir/f"{a.source}.jsonl",a.source,a.mode)
 node.record("node_started");deadline=time.monotonic()+a.duration
 while rclpy.ok() and time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.05)
 node.record("node_stopped");node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
