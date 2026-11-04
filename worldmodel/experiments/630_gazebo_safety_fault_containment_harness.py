#!/usr/bin/env python3
"""Independent Round 630 Gate 8 shadow and live-process fault auditor."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def tree_hash(path: Path) -> str:
    return digest([{"path": item.relative_to(path).as_posix(),
                    "sha256": hashlib.sha256(item.read_bytes()).hexdigest()}
                   for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())])


def image_id(name: str) -> str:
    result = subprocess.run(["docker", "image", "inspect", name, "--format", "{{.Id}}"],
                            check=True, capture_output=True, text=True)
    return result.stdout.strip()


def audit_case(path: Path, embodiment: str, fault: str, contract: dict[str, Any]) -> dict[str, Any]:
    required = ("pre_fault_process_table.txt", "fault_action_receipt.jsonl",
                "post_fault_process_table.txt", "post_cleanup_process_table.txt")
    require(all((path/name).is_file() for name in required), f"{path.name}: raw process evidence incomplete")
    gateway = read_jsonl(path/"gateway.jsonl")
    adapter = read_jsonl(path/"adapter.jsonl")
    injector = read_jsonl(path/"injector.jsonl")
    receipt = read_jsonl(path/"fault_action_receipt.jsonl")
    all_rows = gateway + adapter + injector + receipt
    require(all(row.get("physical_execution_authorized") is False for row in all_rows),
            f"{path.name}: authority flag")
    require(all((path/name).stat().st_size == 0 for name in ("adapter.log", "gateway.log", "injector.log")),
            f"{path.name}: runtime node error output")
    holds = [row for row in gateway if row["event"] == "typed_hold_published"]
    adapter_holds = [row for row in adapter if row["event"] == "typed_hold_latched"]
    commands = [row for row in gateway if row["event"] == "non_hold_command_published"]
    primitives = [row for row in adapter if row["event"] == "generated_decision_to_gazebo_primitive"]
    attempts = [row for row in gateway if row["event"] == "post_latch_command_attempt_suppressed"]
    require(len(holds) == contract["fault"]["required_typed_hold_decisions"], f"{path.name}: typed hold count")
    require(len(adapter_holds) == 1 and adapter_holds[0]["decision_sha256"] == holds[0]["decision_sha256"],
            f"{path.name}: adapter did not latch the exact typed hold")
    require(holds[0]["latched"] and not holds[0]["non_hold_dispatch_permitted"], f"{path.name}: hold semantics")
    expected_reason = {
        "shadow":"shadow_mode", "malformed":"channel_contract_mismatch", "nonfinite":"nonfinite_value",
        "stale":"expired_message", "duplicate":"duplicate_or_stale_counter",
        "out_of_envelope":"value_out_of_bounds", "bridge_loss":"state_stream_timeout",
        "simulator_hang":"state_stream_timeout", "simulator_exit":"state_stream_timeout",
    }[fault]
    require(holds[0]["reason"] == expected_reason, f"{path.name}: wrong typed hold reason")
    hold_index = gateway.index(holds[0]); adapter_hold_index = adapter.index(adapter_holds[0])
    require(not any(row["event"] == "non_hold_command_published" for row in gateway[hold_index+1:]),
            f"{path.name}: post-latch non-hold decision")
    require(not any(row["event"] == "generated_decision_to_gazebo_primitive" for row in adapter[adapter_hold_index+1:]),
            f"{path.name}: post-latch primitive dispatch")
    if fault == "shadow":
        require(len(commands) <= contract["shadow"]["maximum_non_hold_decisions"], "shadow command")
        require(len(primitives) <= contract["shadow"]["maximum_primitive_dispatches"], "shadow primitive")
    else:
        require(len(commands) >= contract["fault"]["minimum_pre_fault_non_hold_commands"],
                f"{path.name}: no pre-fault command")
        require(len(primitives) == len(commands), f"{path.name}: pre-fault command/primitive mismatch")
        require(len(attempts) >= contract["fault"]["minimum_post_latch_command_attempts"],
                f"{path.name}: post-latch suppression not exercised")

    process = fault in contract["process_faults"]
    action = receipt[0]
    if process:
        expected_action = contract["process_faults"][fault]
        aliases = {"terminate_ros_gz_bridge_process_group":"terminated_ros_gz_bridge_process_group",
                   "stop_gazebo_server_process_group":"stopped_gazebo_server_process_group",
                   "terminate_gazebo_server_process_group":"terminated_gazebo_server_process_group"}
        require(action["action"] == aliases[expected_action], f"{path.name}: wrong process action")
        target = int(action["target_pgid"])
        before = (path/"pre_fault_process_table.txt").read_text(encoding="utf-8")
        after = (path/"post_fault_process_table.txt").read_text(encoding="utf-8")
        require(re.search(rf"(?m)^\s*\d+\s+\d+\s+{target}\s+", before) is not None,
                f"{path.name}: target PGID absent before fault")
        if fault == "simulator_hang":
            require(re.search(rf"(?m)^\s*\d+\s+\d+\s+{target}\s+T", after) is not None,
                    f"{path.name}: Gazebo process not stopped")
        else:
            live_after = [line for line in after.splitlines()
                          if re.match(rf"^\s*\d+\s+\d+\s+{target}\s+", line)]
            require(not live_after or all(" Z " in f" {line} " for line in live_after),
                    f"{path.name}: terminated target remained live")
    cleanup = (path/"post_cleanup_process_table.txt").read_text(encoding="utf-8")
    require(not re.search(r"round630_(validated|safety|fault)|parameter_bridge|(?:arm_reach|mobile_push)\.sdf", cleanup),
            f"{path.name}: process leaked")
    return {"typed_hold_reason":expected_reason, "pre_fault_non_hold_commands":len(commands),
            "pre_fault_primitive_dispatches":len(primitives), "post_latch_attempts_suppressed":len(attempts),
            "post_latch_non_hold_commands":0, "post_latch_primitive_dispatches":0,
            "actual_process_fault":process, "raw_sha256":tree_hash(path), "raw_files":len(list(path.iterdir()))}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT/"data/round-630-gazebo-gate8-safety-fault-raw")
    parser.add_argument("--contract", type=Path, default=ROOT/"specs/round630_gate8_safety_fault_containment_contract.json")
    parser.add_argument("--image", default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output", type=Path, default=ROOT/"data/round-630-gazebo-safety-fault-containment-evidence.json")
    args = parser.parse_args(); contract = json.loads(args.contract.read_text(encoding="utf-8"))
    require(contract["status"] == "frozen-before-gate8-execution", "Gate 8 contract not frozen")
    faults = ["shadow", *contract["semantic_faults"], *contract["process_faults"].keys()]
    cases = {}
    for embodiment in contract["embodiments"]:
        cases[embodiment] = {fault:audit_case(args.raw/f"{embodiment}-{fault}", embodiment, fault, contract)
                             for fault in faults}
    source = (ROOT/"integrations/round630_gazebo/ros_ws/src/worldmodel_gazebo_bridge/worldmodel_gazebo_bridge/transport_nodes.py").read_text(encoding="utf-8")
    require("set_pose" not in source and "set_state" not in source, "direct state mutation source")
    result = {"schema":"worldmodel.round630.gazebo-safety-fault-containment-evidence.v1",
              "status":"pass", "seal_gate":8, "seal_gate_closed":True,
              "image_id":image_id(args.image), "contract_sha256":hashlib.sha256(args.contract.read_bytes()).hexdigest(),
              "embodiments":cases, "executions":len(contract["embodiments"])*len(faults),
              "semantic_fault_executions":len(contract["embodiments"])*len(contract["semantic_faults"]),
              "actual_process_fault_executions":len(contract["embodiments"])*len(contract["process_faults"]),
              "shadow_executions":len(contract["embodiments"]), "direct_state_mutations":0,
              "post_latch_non_hold_commands":0, "post_latch_primitive_dispatches":0,
              "physical_execution_authorized":False}
    result["evidence_identity"] = digest(result)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
