#!/usr/bin/env python3
"""Audit raw ROS 2 graph and lifecycle receipts into deterministic evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED_NODES = {"/state_source", "/reasoning_client", "/safety_gateway", "/virtual_device"}
EXPECTED_TOPICS = {
    "/worldmodel/state": "worldmodel_msgs/msg/StateFrame",
    "/worldmodel/proposal": "worldmodel_msgs/msg/ActionProposal",
    "/worldmodel/decision": "worldmodel_msgs/msg/CommandDecision",
    "/worldmodel/acknowledgement": "worldmodel_msgs/msg/Acknowledgement",
    "/worldmodel/outcome": "worldmodel_msgs/msg/Outcome",
}
EXPECTED_ENDPOINT_COUNTS = {
    "state": (1, 2), "proposal": (1, 1), "decision": (1, 1),
    "acknowledgement": (1, 1), "outcome": (1, 1),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw.resolve()
    nodes = set((raw / "graph_nodes.txt").read_text(encoding="utf-8").splitlines())
    topic_lines = (raw / "graph_topics.txt").read_text(encoding="utf-8").splitlines()
    topics = {}
    for line in topic_lines:
        if " [" in line:
            name, type_name = line.split(" [", 1)
            topics[name] = type_name[:-1]
    info_checks = {}
    for stem, (publishers, subscriptions) in EXPECTED_ENDPOINT_COUNTS.items():
        text = (raw / f"topic_{stem}.txt").read_text(encoding="utf-8")
        info_checks[stem] = (
            f"Publisher count: {publishers}" in text
            and f"Subscription count: {subscriptions}" in text
            and "Reliability: RELIABLE" in text
            and "Durability: VOLATILE" in text
            and "Topic type hash: RIHS01_" in text
        )
    event_files = {name: rows(raw / f"{name}.jsonl") for name in
                   ("state_source", "reasoning_client", "safety_gateway", "virtual_device")}
    event_counts = {name: {} for name in event_files}
    for name, records in event_files.items():
        for record in records:
            event = record["event"]
            event_counts[name][event] = event_counts[name].get(event, 0) + 1
    gateway = event_files["safety_gateway"]
    cycle_sets = {
        event: {row["cycle"] for row in gateway if row["event"] == event}
        for event in ("command_published", "acknowledgement_accepted", "outcome_accepted")
    }
    device_cycles = {row["cycle"] for row in event_files["virtual_device"]
                     if row["event"] == "command_executed"}
    closed_cycles = cycle_sets["command_published"] & cycle_sets["acknowledgement_accepted"] \
                    & cycle_sets["outcome_accepted"] & device_cycles
    lifecycle_events = [row for records in event_files.values() for row in records
                        if "receipt" in row]
    receipts = [row["receipt"] for row in lifecycle_events]
    receipt_streams = {}
    for row in lifecycle_events:
        receipt_streams.setdefault((row["node"], row["event"]), []).append(row["receipt"])
    refusals = [row for records in event_files.values() for row in records
                if row["event"].endswith("_refused")]
    doctor = (raw / "ros2_doctor.txt").read_text(encoding="utf-8")
    gates = {
        "exact_four_node_graph": nodes == EXPECTED_NODES,
        "exact_five_typed_topics": all(topics.get(name) == type_name
                                        for name, type_name in EXPECTED_TOPICS.items()),
        "all_endpoint_counts_qos_and_type_hashes": all(info_checks.values()),
        "jazzy_fastdds_runtime": "distribution name      : jazzy" in doctor
                                 and "middleware name    : rmw_fastrtps_cpp" in doctor,
        "at_least_one_closed_lifecycle": len(closed_cycles) >= 1,
        "closed_cycle_sets_are_exact": cycle_sets["command_published"]
                                       == cycle_sets["acknowledgement_accepted"]
                                       == cycle_sets["outcome_accepted"] == device_cycles,
        "all_receipt_streams_unique": all(len(values) == len(set(values))
                                           for values in receipt_streams.values()),
        "no_semantic_refusals": not refusals,
        "all_records_deny_physical_authority": all(
            row.get("physical_execution_authorized") is False
            for records in event_files.values() for row in records
        ),
        "all_nodes_exit_normally": all(
            records[0]["event"] == "node_started" and records[-1]["event"] == "node_stopped"
            for records in event_files.values()
        ),
    }
    passed = all(gates.values())
    files = sorted(path for path in raw.iterdir() if path.is_file())
    evidence = {
        "schema": "worldmodel.round629-ros2-live-graph-evidence.v1",
        "status": "pass" if passed else "fail",
        "gates": gates,
        "graph_nodes": sorted(nodes),
        "typed_topics": {key: topics.get(key) for key in sorted(EXPECTED_TOPICS)},
        "topic_introspection": info_checks,
        "event_counts": event_counts,
        "closed_lifecycles": len(closed_cycles),
        "closed_cycle_minimum": min(closed_cycles) if closed_cycles else None,
        "closed_cycle_maximum": max(closed_cycles) if closed_cycles else None,
        "unique_receipts": len(set(receipts)),
        "semantic_refusals": len(refusals),
        "raw_file_sha256": {path.name: sha(path) for path in files},
        "ros_distribution": "jazzy",
        "rmw_implementation": "rmw_fastrtps_cpp",
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence).encode()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(canonical({key: value for key, value in evidence.items() if key not in ("raw_file_sha256", "event_counts")}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
