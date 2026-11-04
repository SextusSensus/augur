#!/usr/bin/env python3
"""Audit two-embodiment/four-vendor typed lifecycle transport over ROS 2 DDS."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path


def canonical(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load_rows(path): return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def indexed(rows, event):
    result = {row["cycle"]: row for row in rows if row["event"] == event}
    if len(result) != sum(row["event"] == event for row in rows):
        raise ValueError(f"duplicate cycle in {event}")
    return result


def maximum_error(left, right):
    if len(left) != len(right): return math.inf
    return max((abs(a - b) for a, b in zip(left, right)), default=0.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw.resolve()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    expected = set()
    capability_pairs = set()
    vendors = set()
    for embodiment_id, embodiment in manifest["embodiments"].items():
        for vendor in embodiment["vendors"].values():
            vendors.add(vendor["vendor_id"])
            for capability in embodiment["capabilities"]:
                expected.add((embodiment_id, vendor["vendor_id"], capability["family"]))
                capability_pairs.add((embodiment_id, capability["family"]))
    source = load_rows(raw / "state_source.jsonl")
    reasoner = load_rows(raw / "reasoning_client.jsonl")
    gateway = load_rows(raw / "safety_gateway.jsonl")
    device = load_rows(raw / "virtual_device.jsonl")
    streams = {
        "state_published": indexed(source, "state_published"),
        "proposal_published": indexed(reasoner, "proposal_published"),
        "state_accepted": indexed(gateway, "state_accepted"),
        "command_published": indexed(gateway, "command_published"),
        "acknowledgement_accepted": indexed(gateway, "acknowledgement_accepted"),
        "outcome_accepted": indexed(gateway, "outcome_accepted"),
        "command_executed": indexed(device, "command_executed"),
    }
    cycle_sets = [set(value) for value in streams.values()]
    common_cycles = set.intersection(*cycle_sets)
    all_cycles_equal = all(value == cycle_sets[0] for value in cycle_sets)
    scenario_counts = Counter(tuple(row["scenario"]) for row in streams["command_published"].values())
    maximum_numeric_error = 0.0
    lineage_valid = True
    scenario_valid = True
    for cycle in sorted(common_cycles):
        state = streams["state_published"][cycle]
        proposal = streams["proposal_published"][cycle]
        accepted_state = streams["state_accepted"][cycle]
        command = streams["command_published"][cycle]
        ack = streams["acknowledgement_accepted"][cycle]
        outcome = streams["outcome_accepted"][cycle]
        executed = streams["command_executed"][cycle]
        scenarios = {tuple(row["scenario"]) for row in
                     (state, proposal, accepted_state, command, ack, outcome, executed)}
        scenario_valid &= len(scenarios) == 1 and next(iter(scenarios)) in expected
        maximum_numeric_error = max(maximum_numeric_error,
            maximum_error(state["values"], accepted_state["values"]),
            maximum_error([-value for value in state["values"]], proposal["values"]),
            maximum_error(proposal["values"], command["values"]),
            maximum_error(command["values"], executed["values"]),
            maximum_error(command["values"], outcome["values"]))
        lineage_valid &= (
            proposal["state_receipt"] == state["receipt"] == accepted_state["receipt"]
            and command["state_receipt"] == state["receipt"]
            and command["proposal_receipt"] == proposal["receipt"]
            and executed["decision_receipt"] == command["receipt"]
            and ack["decision_receipt"] == command["receipt"]
            and ack["receipt"] == executed["receipt"] == outcome["device_receipt"]
            and outcome["receipt"] == executed["outcome_receipt"]
        )
    all_rows = source + reasoner + gateway + device
    refusals = [row for row in all_rows if row["event"].endswith("_refused")]
    gates = {
        "manifest_declares_two_embodiments": len(manifest["embodiments"]) == 2,
        "manifest_declares_four_vendor_layouts": len(vendors) == 4,
        "manifest_declares_eight_typed_capabilities": len(capability_pairs) == 8,
        "all_sixteen_family_vendor_paths_execute": set(scenario_counts) == expected,
        "minimum_two_cycles_per_path": min(scenario_counts.values(), default=0) >= 2,
        "at_least_thirty_two_closed_lifecycles": len(common_cycles) >= 32,
        "all_lifecycle_cycle_sets_are_exact": all_cycles_equal,
        "scenario_identity_is_preserved": scenario_valid,
        "numeric_transport_is_exact": maximum_numeric_error == 0.0,
        "receipt_lineage_is_exact": lineage_valid,
        "no_semantic_refusals": not refusals,
        "normal_process_start_stop": all(rows[0]["event"] == "node_started" and rows[-1]["event"] == "node_stopped"
                                         for rows in (source, reasoner, gateway, device)),
        "physical_authority_is_false": all(row.get("physical_execution_authorized") is False for row in all_rows),
    }
    files = sorted(raw.glob("*.jsonl"))
    evidence = {
        "schema": "worldmodel.round629-ros2-two-embodiment-conformance.v1",
        "status": "pass" if all(gates.values()) else "fail",
        "gates": gates,
        "embodiments": sorted(manifest["embodiments"]),
        "vendor_layouts": len(vendors),
        "typed_capabilities": len(capability_pairs),
        "family_vendor_paths": len(scenario_counts),
        "closed_lifecycles": len(common_cycles),
        "minimum_cycles_per_path": min(scenario_counts.values(), default=0),
        "maximum_cycles_per_path": max(scenario_counts.values(), default=0),
        "maximum_numeric_transport_error": maximum_numeric_error,
        "semantic_refusals": len(refusals),
        "scenario_counts": {"|".join(key): value for key, value in sorted(scenario_counts.items())},
        "raw_file_sha256": {path.name: sha(path) for path in files},
        "manifest_identity": manifest["manifest_identity"],
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence).encode()).hexdigest()
    args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(canonical({key: value for key, value in evidence.items() if key not in ("raw_file_sha256", "scenario_counts")}))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__": raise SystemExit(main())
