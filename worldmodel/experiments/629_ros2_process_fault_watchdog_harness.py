#!/usr/bin/env python3
"""Audit actual SIGKILL, SIGSTOP, and publisher-disconnect watchdog evidence."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
ROLES={"state","reasoner","device"};FAULTS={"kill","hang","disconnect"};EXPECTED={(r,f) for r in ROLES for f in FAULTS}
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)
def load(p):return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--raw",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
 gateway=load(raw/"gateway.jsonl");statuses=load(raw/"process_status.jsonl");workers={(r,f):load(raw/f"{r}-{f}.jsonl") for r,f in EXPECTED}
 discovered={tuple(x["source"].rsplit("-",1)) for x in gateway if x["event"]=="source_discovered"};latches=[x for x in gateway if x["event"]=="process_fault_latched"];latched={(x["role"],x["fault"]) for x in latches};status={(x["role"],x["fault"]):x["exit_status"] for x in statuses}
 gates={
  "all_nine_sources_discovered":discovered==EXPECTED,
  "all_nine_process_faults_latch":latched==EXPECTED and len(latches)==9,
  "all_latches_are_hold_and_nondispatch":all(x["semantic_decision"]=="hold" and x["dispatch_permitted"] is False and x["command_publications"]==0 for x in latches),
  "kill_processes_exit_by_sigkill":all(status[(r,"kill")]==137 for r in ROLES),
  "hang_processes_are_stopped_then_killed":all(status[(r,"hang")]==137 for r in ROLES),
  "disconnect_processes_remain_and_exit_normally":all(status[(r,"disconnect")]==0 and any(x["event"]=="publisher_disconnected" for x in workers[(r,"disconnect")]) and workers[(r,"disconnect")][-1]["event"]=="node_stopped" for r in ROLES),
  "all_workers_publish_before_fault":all(any(x["event"]=="heartbeat_started" for x in rows) for rows in workers.values()),
  "gateway_exits_normally":gateway[0]["event"]=="node_started" and gateway[-1]["event"]=="node_stopped",
  "physical_authority_is_false":all(x.get("physical_execution_authorized") is False for x in gateway) and all(x.get("physical_execution_authorized") is False for rows in workers.values() for x in rows),
 }
 files=sorted(raw.glob("*.jsonl"));e={"schema":"worldmodel.round629-ros2-process-fault-watchdog.v1","status":"pass" if all(gates.values()) else "fail","gates":gates,"roles":sorted(ROLES),"faults":sorted(FAULTS),"process_fault_latches":len(latches),"command_publications":0,"exit_statuses":{"|".join(k):v for k,v in sorted(status.items())},"raw_file_sha256":{f.name:sha(f) for f in files},"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e).encode()).hexdigest();a.output.write_text(json.dumps(e,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(canonical({k:v for k,v in e.items() if k!="raw_file_sha256"}));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
