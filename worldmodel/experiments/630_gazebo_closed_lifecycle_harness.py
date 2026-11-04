#!/usr/bin/env python3
"""Audit Gate 4 closed measured-state-to-outcome Gazebo lifecycles."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EMBODIMENTS = {
    "arm6_gripper": {"world": "arm_reach", "width": 6, "primitive": "/worldmodel/arm/shoulder_pan/cmd_pos"},
    "mobile_manipulator": {"world": "mobile_push", "width": 2, "primitive": "/worldmodel/mobile/cmd_vel"},
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def by_event(items: list[dict[str, Any]], event: str) -> list[dict[str, Any]]:
    return [item for item in items if item["event"] == event]


def indexed(items: list[dict[str, Any]], event: str) -> dict[int, dict[str, Any]]:
    selected = by_event(items, event)
    result = {item["cycle"]: item for item in selected}
    require(len(result) == len(selected), f"{event}: duplicate cycle")
    require(sorted(result) == list(range(1, 41)), f"{event}: cycles are not exactly 1..40")
    return result


def audit_one(raw: Path, name: str, config: dict[str, Any]) -> dict[str, Any]:
    adapter = read_jsonl(raw / f"{name}_adapter.jsonl")
    reasoner = read_jsonl(raw / f"{name}_reasoner.jsonl")
    gateway = read_jsonl(raw / f"{name}_gateway.jsonl")
    require(all(not item["physical_execution_authorized"] for item in adapter + reasoner + gateway),
            f"{name}: physical authority asserted")

    proposals = indexed(reasoner, "proposal_published")
    completed = indexed(reasoner, "lifecycle_completed")
    commands = indexed(gateway, "command_published")
    gateway_acks = indexed(gateway, "acknowledgement_accepted")
    gateway_outcomes = indexed(gateway, "outcome_accepted")
    dispatches = indexed(adapter, "generated_decision_to_gazebo_primitive")
    adapter_acks = indexed(adapter, "command_acknowledgement_published")
    adapter_outcomes = indexed(adapter, "measured_outcome_published")

    conversions = by_event(adapter, "gazebo_state_to_generated")
    require(len(conversions) >= 80, f"{name}: insufficient measured Gazebo states")
    require([item["cycle"] for item in conversions] == list(range(1, len(conversions) + 1)),
            f"{name}: raw measured-state cycles are not contiguous")
    sim_times = [item["simulator_time_ns"] for item in conversions]
    require(all(time > 0 for time in sim_times), f"{name}: missing Gazebo simulator timestamp")
    require(all(after > before for before, after in zip(sim_times, sim_times[1:])),
            f"{name}: Gazebo simulator time is not strictly monotonic")
    states = {item["receipt"]: item for item in conversions}
    require(len(states) == len(conversions), f"{name}: duplicate measured-state receipt")

    hash_fields = ("proposal_sha256", "decision_sha256", "device_receipt", "outcome_sha256")
    populations = {field: [] for field in hash_fields}
    outcome_times: list[int] = []
    for cycle in range(1, 41):
        proposal = proposals[cycle]; command = commands[cycle]
        dispatch = dispatches[cycle]; adapter_ack = adapter_acks[cycle]
        gateway_ack = gateway_acks[cycle]; adapter_outcome = adapter_outcomes[cycle]
        gateway_outcome = gateway_outcomes[cycle]; completion = completed[cycle]
        require(proposal["state_receipt"] in states, f"{name} cycle {cycle}: proposal state was not measured")
        require(command["state_receipt"] == proposal["state_receipt"] and
                command["proposal_sha256"] == proposal["proposal_sha256"],
                f"{name} cycle {cycle}: state-to-proposal lineage broke")
        require(dispatch["decision_sha256"] == command["decision_sha256"],
                f"{name} cycle {cycle}: command dispatch lineage broke")
        require(adapter_ack["decision_sha256"] == command["decision_sha256"] and
                gateway_ack["decision_sha256"] == command["decision_sha256"] and
                adapter_ack["device_receipt"] == gateway_ack["device_receipt"],
                f"{name} cycle {cycle}: acknowledgement lineage broke")
        require(adapter_outcome["device_receipt"] == gateway_ack["device_receipt"] == completion["device_receipt"],
                f"{name} cycle {cycle}: outcome device lineage broke")
        require(adapter_outcome["outcome_sha256"] == gateway_outcome["outcome_sha256"] == completion["outcome_sha256"],
                f"{name} cycle {cycle}: outcome identity lineage broke")
        require(gateway_outcome["state_receipt"] == proposal["state_receipt"] and
                gateway_outcome["proposal_sha256"] == proposal["proposal_sha256"] and
                gateway_outcome["decision_sha256"] == command["decision_sha256"],
                f"{name} cycle {cycle}: complete gateway lineage broke")
        measured_outcome = states.get(adapter_outcome["state_receipt"])
        require(measured_outcome is not None and measured_outcome["values"] == adapter_outcome["values"] == gateway_outcome["values"],
                f"{name} cycle {cycle}: outcome is not the recorded post-command Gazebo state")
        require(len(adapter_outcome["values"]) == config["width"] and
                all(math.isfinite(value) for value in adapter_outcome["values"]),
                f"{name} cycle {cycle}: malformed outcome vector")
        require(adapter_outcome["simulator_time_ns"] == measured_outcome["simulator_time_ns"] and
                adapter_outcome["simulator_time_ns"] > states[proposal["state_receipt"]]["simulator_time_ns"],
                f"{name} cycle {cycle}: outcome does not follow proposal state in simulator time")
        outcome_times.append(adapter_outcome["simulator_time_ns"])
        for field, item in (("proposal_sha256", proposal), ("decision_sha256", command),
                            ("device_receipt", gateway_ack), ("outcome_sha256", gateway_outcome)):
            populations[field].append(item[field])

    require(all(len(values) == len(set(values)) == 40 for values in populations.values()),
            f"{name}: stale or duplicate lifecycle identity accepted")
    require(all(after > before for before, after in zip(outcome_times, outcome_times[1:])),
            f"{name}: lifecycle outcome simulator time is not monotonic")
    require(not any("refused" in item["event"] for item in adapter + reasoner + gateway),
            f"{name}: refusal occurred in accepted population")

    topic_text = (raw / f"{name}_ros_topics.txt").read_text(encoding="utf-8")
    required_types = {
        f"/worldmodel/gazebo/{name}/state": "worldmodel_msgs/msg/StateFrame",
        f"/worldmodel/gazebo/{name}/verified_state": "worldmodel_msgs/msg/StateFrame",
        f"/worldmodel/gazebo/{name}/proposal": "worldmodel_msgs/msg/ActionProposal",
        f"/worldmodel/gazebo/{name}/decision": "worldmodel_msgs/msg/CommandDecision",
        f"/worldmodel/gazebo/{name}/acknowledgement": "worldmodel_msgs/msg/Acknowledgement",
        f"/worldmodel/gazebo/{name}/outcome": "worldmodel_msgs/msg/Outcome",
    }
    for topic, kind in required_types.items():
        require(f"{topic} [{kind}]" in topic_text, f"{name}: missing typed lifecycle topic {topic}")
    require(config["primitive"] in (raw / f"{name}_gz_topics.txt").read_text(encoding="utf-8"),
            f"{name}: Gazebo primitive topic absent")
    process_text = (raw / f"{name}_processes.txt").read_text(encoding="utf-8")
    require(all(token in process_text for token in (f"{config['world']}.sdf", "parameter_bridge",
                                                      "round630_validated_adapter", "round630_lifecycle_gateway",
                                                      "round630_lifecycle_reasoner")), f"{name}: lifecycle process graph incomplete")
    other = "mobile_manipulator" if name == "arm6_gripper" else "arm6_gripper"
    require(other not in process_text, f"{name}: other embodiment leaked into process graph")
    post = (raw / f"{name}_post_cleanup_processes.txt").read_text(encoding="utf-8")
    require(not re.search(rf"{config['world']}\.sdf|round630_(validated|lifecycle)|parameter_bridge", post),
            f"{name}: lifecycle process survived cleanup")
    for role in ("adapter", "gateway", "reasoner"):
        require((raw / f"{name}_{role}.log").read_text(encoding="utf-8") == "",
                f"{name}: {role} emitted runtime errors or warnings")

    return {
        "closed_lifecycles": 40,
        "measured_gazebo_states": len(conversions),
        "first_simulator_time_ns": sim_times[0],
        "last_simulator_time_ns": sim_times[-1],
        "strictly_monotonic_simulator_time": True,
        "exact_state_proposal_decision_ack_outcome_lineages": 40,
        "unique_state_receipts": len(states),
        "unique_proposals": 40,
        "unique_decisions": 40,
        "unique_device_receipts": 40,
        "unique_outcomes": 40,
        "stale_cycle_acceptances": 0,
        "process_group_cleanup_verified": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "round-630-gazebo-closed-lifecycle-raw")
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    audits = {name: audit_one(args.raw, name, config) for name, config in EMBODIMENTS.items()}
    image = json.loads(subprocess.run(["docker", "image", "inspect", args.image], check=True,
                                      capture_output=True, text=True).stdout)[0]
    raw_files = sorted(path for path in args.raw.iterdir() if path.is_file())
    result = {
        "schema": "worldmodel.round630.gazebo-closed-lifecycle-evidence.v1",
        "status": "pass",
        "seal_gate": 4,
        "seal_gate_closed": True,
        "image_id": image["Id"],
        "embodiments": audits,
        "closed_lifecycles_total": sum(item["closed_lifecycles"] for item in audits.values()),
        "minimum_closed_lifecycles_per_embodiment": 32,
        "accepted_stale_cycles": 0,
        "lineage_failures": 0,
        "runtime_node_log_bytes": 0,
        "physical_execution_authorized": False,
        "raw_files": len(raw_files),
        "raw_evidence_sha256": hashlib.sha256(b"".join(
            path.name.encode() + b"\0" + path.read_bytes() for path in raw_files)).hexdigest(),
    }
    result["evidence_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
