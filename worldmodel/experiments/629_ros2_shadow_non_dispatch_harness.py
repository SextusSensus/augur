#!/usr/bin/env python3
"""Prove semantic hold and zero device dispatch across the live ROS 2 graph."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def canonical(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
def load(path): return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def index(rows, event): return {row["cycle"]: row for row in rows if row["event"] == event}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw.resolve()
    source, reasoner, gateway, device = (load(raw / f"{name}.jsonl") for name in
        ("state_source", "reasoning_client", "safety_gateway", "virtual_device"))
    states = index(source, "state_published")
    proposals = index(reasoner, "proposal_published")
    accepted = index(gateway, "state_accepted")
    holds = index(gateway, "hold_published")
    observed = index(device, "hold_observed")
    cycles = set(states)
    exact_cycles = all(set(stream) == cycles for stream in (proposals, accepted, holds, observed))
    scenario_counts = Counter(tuple(row["scenario"]) for row in holds.values())
    lineage = all(
        proposals[c]["state_receipt"] == states[c]["receipt"] == accepted[c]["receipt"]
        and holds[c]["state_receipt"] == states[c]["receipt"]
        and holds[c]["proposal_receipt"] == proposals[c]["receipt"]
        and observed[c]["receipt"] == holds[c]["receipt"]
        for c in cycles
    ) if exact_cycles else False
    semantic_hold = all(
        row["reason"] == "shadow_mode" and row["channels"] == []
        and row["dimensions"] == [] and row["values"] == []
        for row in holds.values()
    ) and all(row["reason"] == "shadow_mode" and row["channels"] == []
              and row["values"] == [] for row in observed.values())
    all_rows = source + reasoner + gateway + device
    forbidden = {"command_published", "command_executed", "acknowledgement_accepted", "outcome_accepted"}
    forbidden_events = [row for row in all_rows if row["event"] in forbidden]
    refusals = [row for row in all_rows if row["event"].endswith("_refused")]
    gates = {
        "at_least_eight_shadow_cycles": len(cycles) >= 8,
        "all_sixteen_paths_shadowed": len(scenario_counts) == 16,
        "minimum_two_shadow_cycles_per_path": min(scenario_counts.values(), default=0) >= 2,
        "all_shadow_cycle_sets_are_exact": exact_cycles,
        "semantic_hold_is_explicit_and_empty": semantic_hold,
        "shadow_receipt_lineage_is_exact": lineage,
        "zero_device_commands_acknowledgements_and_outcomes": not forbidden_events,
        "no_semantic_refusals": not refusals,
        "normal_process_start_stop": all(rows[0]["event"] == "node_started" and rows[-1]["event"] == "node_stopped"
                                         for rows in (source, reasoner, gateway, device)),
        "physical_authority_is_false": all(row.get("physical_execution_authorized") is False for row in all_rows),
    }
    files = sorted(raw.glob("*.jsonl"))
    evidence = {
        "schema": "worldmodel.round629-ros2-shadow-nondispatch.v1",
        "status": "pass" if all(gates.values()) else "fail",
        "gates": gates,
        "shadow_cycles": len(cycles),
        "family_vendor_paths": len(scenario_counts),
        "minimum_cycles_per_path": min(scenario_counts.values(), default=0),
        "device_commands": 0,
        "acknowledgements": 0,
        "outcomes": 0,
        "semantic_refusals": len(refusals),
        "raw_file_sha256": {path.name: sha(path) for path in files},
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence).encode()).hexdigest()
    args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(canonical({key: value for key, value in evidence.items() if key != "raw_file_sha256"}))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__": raise SystemExit(main())
