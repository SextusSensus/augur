#!/usr/bin/env python3
"""Audit real DDS QoS plus independent timing and heartbeat enforcement."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def canonical(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
def load(path): return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    raw = args.raw.resolve(); publisher = load(raw / "publisher.jsonl"); subscriber = load(raw / "subscriber.jsonl")
    contract_info = (raw / "topic_contract.txt").read_text(encoding="utf-8")
    lifespan_info = (raw / "topic_lifespan_probe.txt").read_text(encoding="utf-8")
    timing_info = (raw / "topic_timing_state.txt").read_text(encoding="utf-8")
    heartbeat_info = (raw / "topic_heartbeat.txt").read_text(encoding="utf-8")
    accepted = [row for row in subscriber if row["event"] == "timing_state_accepted"]
    refused = [row for row in subscriber if row["event"] == "timing_state_refused"]
    deadlines = [row for row in subscriber if row["event"] == "dds_deadline_missed"]
    lifespan_accepted = [row for row in subscriber if row["event"] == "lifespan_sample_accepted"]
    lifespan_refused = [row for row in subscriber if row["event"] == "lifespan_sample_refused"]
    expected_faults = {"expired_message", "future_message", "excessive_lifetime",
                       "invalid_validity_interval", "nonmonotonic_sequence_or_cycle"}
    all_rows = publisher + subscriber
    gates = {
        "late_joiner_receives_durable_contract": sum(row["event"] == "late_contract_accepted" for row in subscriber) == 1,
        "contract_qos_is_reliable_transient_local": "Reliability: RELIABLE" in contract_info and "Durability: TRANSIENT_LOCAL" in contract_info,
        "lifecycle_qos_is_reliable_volatile_bounded": "Reliability: RELIABLE" in timing_info and "Durability: VOLATILE" in timing_info
                                                      and "Lifespan: 500000000 nanoseconds" in timing_info
                                                      and "Deadline: 300000000 nanoseconds" in timing_info,
        "heartbeat_qos_is_reliable_volatile_bounded": "Reliability: RELIABLE" in heartbeat_info and "Durability: VOLATILE" in heartbeat_info
                                                      and "Lifespan: 500000000 nanoseconds" in heartbeat_info
                                                      and "Deadline: 300000000 nanoseconds" in heartbeat_info,
        "lifespan_probe_is_transient_and_bounded": "Durability: TRANSIENT_LOCAL" in lifespan_info
                                                   and "Lifespan: 250000000 nanoseconds" in lifespan_info,
        "expired_lifespan_sample_never_accepted": not lifespan_accepted
                                                  and all(row["cycle_before"] == row["cycle_after"] for row in lifespan_refused),
        "dds_deadline_event_detected": bool(deadlines) and deadlines[-1]["total_count"] >= 1,
        "only_valid_cycles_advance": [(row["cycle"], row["sequence"]) for row in accepted] == [(1, 1), (2, 2)],
        "all_five_timing_faults_are_distinct": {row["fault_class"] for row in refused} == expected_faults,
        "faults_do_not_advance_cycle": all(row["cycle_before"] == row["cycle_after"] for row in refused),
        "heartbeat_valid_and_identity_fault_detected": sum(row["event"] == "heartbeat_accepted" for row in subscriber) == 1
                                                        and [row["fault_class"] for row in subscriber if row["event"] == "heartbeat_refused"] == ["heartbeat_identity_mismatch"],
        "normal_process_start_stop": all(rows[0]["event"] == "node_started" and rows[-1]["event"] == "node_stopped"
                                         for rows in (publisher, subscriber)),
        "physical_authority_is_false": all(row.get("physical_execution_authorized") is False for row in all_rows),
    }
    files = sorted(raw.iterdir())
    evidence = {
        "schema": "worldmodel.round629-ros2-qos-timing.v1", "status": "pass" if all(gates.values()) else "fail",
        "gates": gates, "timing_states_accepted": len(accepted), "timing_states_refused": len(refused),
        "timing_fault_classes": sorted(row["fault_class"] for row in refused),
        "dds_deadline_events": len(deadlines), "dds_deadline_total_count": deadlines[-1]["total_count"] if deadlines else 0,
        "expired_lifespan_middleware_deliveries": len(lifespan_refused), "expired_lifespan_acceptances": len(lifespan_accepted),
        "heartbeat_acceptances": sum(row["event"] == "heartbeat_accepted" for row in subscriber),
        "heartbeat_refusals": sum(row["event"] == "heartbeat_refused" for row in subscriber),
        "raw_file_sha256": {path.name: sha(path) for path in files if path.is_file()},
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence).encode()).hexdigest()
    args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(canonical({key: value for key, value in evidence.items() if key != "raw_file_sha256"}))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__": raise SystemExit(main())
