#!/usr/bin/env python3
"""Audit late discovery, restart rebinding, stale-cache exclusion, and domain isolation."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)
def load(p):return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--raw",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();files=sorted(raw.glob("*.jsonl"));rows={f.stem:load(f) for f in files};g=rows["gateway"];late=rows["late_probe"]
 bound=[x["epoch"] for x in g if x["event"]=="fresh_contract_bound"];accepted=[x["epoch"] for x in g if x["event"]=="heartbeat_accepted"];unbound=[x for x in g if x["event"]=="heartbeat_refused_unbound"]
 gates={
  "late_epoch_one_participant_discovered":bound and bound[0]==1 and accepted.count(1)>0,
  "epoch_one_loss_latches_hold":any(x["event"]=="participant_loss_latched" and x["epoch"]==1 and x["semantic_decision"]=="hold" and x["dispatch_permitted"] is False for x in g),
  "stale_durable_contract_not_delivered":any(x["event"]=="late_probe_complete" and x["contracts_received"]==0 for x in late) and not any(x["event"]=="stale_contract_delivered" for x in late),
  "epoch_two_refused_before_fresh_contract":any(x["epoch"]==2 and x["bound_epoch"]==1 for x in unbound),
  "fresh_epoch_two_contract_rebinds":bound==[1,2] and accepted.count(2)>0,
  "epoch_one_replay_refused_after_rebind":any(x["epoch"]==1 and x["bound_epoch"]==2 for x in unbound),
  "alien_domain_is_invisible":not any(x["event"]=="alien_heartbeat_seen" for x in g),
  "all_processes_exit_normally":all(v[0]["event"]=="node_started" and v[-1]["event"]=="node_stopped" for v in rows.values()),
  "physical_authority_is_false":all(x.get("physical_execution_authorized") is False for v in rows.values() for x in v),
 }
 e={"schema":"worldmodel.round629-ros2-restart-domain-isolation.v1","status":"pass" if all(gates.values()) else "fail","gates":gates,"bound_epochs":bound,"epoch_one_heartbeat_acceptances":accepted.count(1),"prebind_epoch_two_refusals":sum(x["epoch"]==2 and x["bound_epoch"]==1 for x in unbound),"epoch_one_replay_refusals":sum(x["epoch"]==1 and x["bound_epoch"]==2 for x in unbound),"epoch_two_heartbeat_acceptances":accepted.count(2),"stale_contract_deliveries":sum(x["event"]=="stale_contract_delivered" for x in late),"alien_heartbeats_seen":sum(x["event"]=="alien_heartbeat_seen" for x in g),"raw_file_sha256":{f.name:sha(f) for f in files},"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e).encode()).hexdigest();a.output.write_text(json.dumps(e,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(canonical({k:v for k,v in e.items() if k!="raw_file_sha256"}));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
