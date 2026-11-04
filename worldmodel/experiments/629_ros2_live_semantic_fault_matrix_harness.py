#!/usr/bin/env python3
"""Audit three-role live DDS semantic fault injection."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

ROLES={"state","reasoner","device"}; FAULTS={"delay","duplicate","reorder","corrupt","oversize","nonfinite"}
def canonical(v): return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)
def load(p): return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(); p.add_argument("--raw",type=Path,required=True); p.add_argument("--output",type=Path,required=True); a=p.parse_args(); raw=a.raw.resolve()
 files=sorted(raw.glob("*.jsonl")); rows={f.stem:load(f) for f in files}; gateway=rows["gateway"]
 seeds=[r for r in gateway if r["event"]=="seed_accepted"]; latches=[r for r in gateway if r["event"]=="fault_latched"]
 cases={(r["role"],r["fault"]) for r in latches}; expected={(r,f) for r in ROLES for f in FAULTS}
 gates={
  "all_three_role_seeds_accepted":{r["role"] for r in seeds}==ROLES and len(seeds)==3,
  "all_eighteen_atomic_cases_latch":cases==expected and len(latches)==18,
  "every_latch_is_semantic_hold":all(r["semantic_decision"]=="hold" for r in latches),
  "zero_dispatch_permitted":all(r["dispatch_permitted"] is False for r in latches),
  "faults_do_not_advance_role_cycle":all(r["cycle_before"]==r["cycle_after"]==10 for r in latches),
  "expected_fault_class_mapping":all(r["fault_class"]=={"delay":"expired_message","duplicate":"nonmonotonic_sequence_or_cycle","reorder":"nonmonotonic_sequence_or_cycle","corrupt":"mismatched_manifest_identity","oversize":"channel_contract_mismatch","nonfinite":"nonfinite_value"}[r["fault"]] for r in latches),
  "no_unexpected_fault_acceptance":not any(r["event"]=="unexpected_fault_acceptance" for r in gateway),
  "all_processes_start_and_stop":all(v[0]["event"]=="node_started" and v[-1]["event"]=="node_stopped" for v in rows.values()),
  "physical_authority_is_false":all(r.get("physical_execution_authorized") is False for v in rows.values() for r in v),
 }
 e={"schema":"worldmodel.round629-ros2-live-semantic-fault-matrix.v1","status":"pass" if all(gates.values()) else "fail","gates":gates,"roles":sorted(ROLES),"faults_per_role":len(FAULTS),"atomic_fault_latches":len(latches),"dispatches":0,"raw_file_sha256":{f.name:sha(f) for f in files},"physical_execution_authorized":False}; e["evidence_identity"]=hashlib.sha256(canonical(e).encode()).hexdigest(); a.output.write_text(json.dumps(e,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(canonical({k:v for k,v in e.items() if k!="raw_file_sha256"})); return 0 if e["status"]=="pass" else 1
if __name__=="__main__": raise SystemExit(main())
