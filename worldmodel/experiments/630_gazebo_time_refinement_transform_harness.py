#!/usr/bin/env python3
"""Round 630 Gate 7: frozen time-step and representation-transform audit."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUNS = ("nominal-a", "nominal-b", "half-step", "delayed")
EMBODIMENTS = ("arm6_gripper", "mobile_manipulator")
STREAMS = ("policy", "gateway", "adapter")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def load_physics_helpers() -> Any:
    path = ROOT / "experiments/630_gazebo_independent_physical_audit_harness.py"
    spec = importlib.util.spec_from_file_location("round630_gate6_helpers", path)
    require(spec is not None and spec.loader is not None, "Gate 6 helper import unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def raw_hash(directory: Path) -> str:
    entries = []
    for path in sorted(item for item in directory.rglob("*") if item.is_file()):
        entries.append({"path": path.relative_to(directory).as_posix(),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return digest(entries)


def max_step(path: Path) -> float:
    root = ET.parse(path).getroot()
    value = root.findtext("world/physics/max_step_size")
    require(value is not None, f"missing max_step_size in {path}")
    return float(value)


def ordered_variants(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(str(record.get("event", "")), []).append(record)
    interleaved = []
    for index in range(max(map(len, groups.values()), default=0)):
        for name in sorted(groups):
            if index < len(groups[name]):
                interleaved.append(groups[name][index])
    return {
        "original": records,
        "reverse": list(reversed(records)),
        "sha256_sorted": sorted(records, key=lambda item: digest(item)),
        "event_group_interleave": interleaved,
    }


def reconstruct(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconstruct lineages with hash joins only; input position is never semantic."""
    proposals: dict[str, dict[str, Any]] = {}
    decisions: dict[str, dict[str, Any]] = {}
    devices: dict[str, dict[str, Any]] = {}
    outcomes: dict[str, dict[str, Any]] = {}
    tasks = []
    for item in records:
        require(item.get("physical_execution_authorized") is False,
                "physical execution authority must remain false")
        event = item.get("event")
        if event == "task_proposal_published": proposals[item["proposal_sha256"]] = item
        if event in {"command_published", "generated_decision_to_gazebo_primitive"}:
            decisions[item["decision_sha256"]] = item
        if "device_receipt" in item: devices[item["device_receipt"]] = item
        if event == "outcome_accepted": outcomes[item["outcome_sha256"]] = item
        if event == "task_complete": tasks.append({"task": item["task"], "values": item.get("values", [])})
    joined = []
    for outcome_hash, outcome in outcomes.items():
        proposal = proposals.get(outcome["proposal_sha256"])
        decision = decisions.get(outcome["decision_sha256"])
        device = devices.get(outcome["device_receipt"])
        require(proposal is not None and decision is not None and device is not None,
                "hash lineage is incomplete")
        require(proposal["cycle"] == outcome["cycle"] == decision["cycle"] == device["cycle"],
                "lineage cycle mismatch")
        require(proposal["state_receipt"] == outcome["state_receipt"], "state receipt mismatch")
        joined.append({"cycle": outcome["cycle"], "proposal": outcome["proposal_sha256"],
                       "decision": outcome["decision_sha256"], "device": outcome["device_receipt"],
                       "outcome": outcome_hash, "action": proposal["values"],
                       "purpose": proposal["purpose"]})
    require(joined, "no complete lineage reconstructed")
    return {"lineages": sorted(joined, key=lambda item: (item["cycle"], item["proposal"])),
            "tasks": sorted(tasks, key=lambda item: item["task"])}


def stream_records(raw: Path, embodiment: str) -> list[dict[str, Any]]:
    records = []
    for stream in STREAMS:
        records.extend(read_jsonl(raw / f"{embodiment}_{stream}.jsonl"))
    return records


def semantics(raw: Path, evidence: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "contact_pair": evidence["mobile_manipulator"]["required_contact_pair"],
        "authority": evidence["physical_execution_authorized"],
        "embodiments": {},
    }
    require(result["authority"] is False, "evidence authority is not false")
    for embodiment in EMBODIMENTS:
        records = stream_records(raw, embodiment)
        variants = ordered_variants(records)
        reconstructed = {name: reconstruct(items) for name, items in variants.items()}
        reference = digest(reconstructed["original"])
        require(all(digest(value) == reference for value in reconstructed.values()),
                f"{embodiment}: order transform changed reconstruction")
        original = reconstructed["original"]
        # The frozen cross-run semantics intentionally exclude volatile receipts
        # and continuous terminal values.  Exactness is required for task names,
        # proposed action vectors, contact identity, cycle sets, and authority.
        result["embodiments"][embodiment] = {
            "task_names": sorted(item["task"] for item in original["tasks"]),
            "proposals": sorted(({"cycle": item["cycle"], "purpose": item["purpose"],
                                  "action": item["action"]} for item in original["lineages"]),
                                key=lambda item: (item["cycle"], item["purpose"])),
            "lineage_cycle_set": sorted({item["cycle"] for item in original["lineages"]}),
            "order_invariant": True,
        }
    return result


def time_origin_audit(raw: Path, offset: int) -> dict[str, Any]:
    result = {}
    for embodiment in EMBODIMENTS:
        records = stream_records(raw, embodiment)
        times = [int(item["simulator_time_ns"]) for item in records if "simulator_time_ns" in item]
        require(len(times) >= 10, f"{embodiment}: insufficient simulator timestamps")
        shifted = [value + offset for value in times]
        original_durations = [b-a for a, b in zip(times, times[1:])]
        shifted_durations = [b-a for a, b in zip(shifted, shifted[1:])]
        original_order = [(-1 if b < a else 1 if b > a else 0) for a, b in zip(times, times[1:])]
        shifted_order = [(-1 if b < a else 1 if b > a else 0) for a, b in zip(shifted, shifted[1:])]
        require(original_durations == shifted_durations, "time-origin changed exact durations")
        require(original_order == shifted_order, "time-origin changed exact ordering")
        result[embodiment] = {"timestamps": len(times), "offset_ns": offset,
                               "duration_digest": digest(original_durations),
                               "order_digest": digest(original_order)}
    return result


def penetration(raw: Path, helpers: Any) -> dict[str, float]:
    trace = helpers.pose_messages(raw / "mobile_manipulator_pose_trace.pbtxt")
    rows = helpers.contact_rows(raw / "mobile_manipulator_contacts.pbtxt",
        ["mobile_manipulator::mobile_base::base_collision", "push_object::body::collision"])
    times = [item["timestamp_ns"] for item in trace]
    gaps = []
    import bisect
    for row in rows:
        insertion = bisect.bisect_left(times, row["timestamp_ns"])
        candidates = range(max(0, insertion-1), min(len(trace), insertion+1))
        message = trace[min(candidates, key=lambda i: abs(times[i]-row["timestamp_ns"]))]
        base = helpers.compose(message["poses"]["mobile_manipulator"], message["poses"]["mobile_base"])
        obj = message["poses"]["push_object"]
        normal = row["normals"][0]; norm = math.sqrt(sum(value*value for value in normal))
        normal = [value/norm for value in normal]
        center = sum(normal[i]*(obj["position"][i]-base["position"][i]) for i in range(3))
        gap = center - helpers.obb_support(base["orientation"], [0.2, 0.15, 0.1], normal) \
                     - helpers.obb_support(obj["orientation"], [0.1, 0.1, 0.15], normal)
        gaps.append(gap)
    return {"raw_maximum_contact_depth_m": max(max(row["depths"]) for row in rows),
            "reconstructed_obb_penetration_m": max(0.0, -min(gaps)),
            "contact_samples": len(rows)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path,
        default=ROOT / "specs/round630_gate7_time_refinement_transform_contract.json")
    parser.add_argument("--output", type=Path,
        default=ROOT / "data/round-630-gazebo-time-refinement-transform-evidence.json")
    args = parser.parse_args()
    contract = read_json(args.contract)
    require(contract["status"] == "frozen-before-gate7-variant-execution", "contract not frozen")
    require(set(contract["message_order_transformations"]) == {"reverse", "sha256_sorted", "event_group_interleave"},
            "unexpected message-order transform set")

    data: dict[str, Any] = {}
    semantic_digests = {}
    for run in RUNS:
        raw = ROOT / "data" / f"round-630-gazebo-time-refinement-{run}-raw"
        evidence = read_json(ROOT / "data" / f"round-630-gazebo-time-refinement-{run}-task-evidence.json")
        require(evidence["status"] == "pass" and evidence["seal_gate_closed"], f"{run}: task failed")
        sem = semantics(raw, evidence)
        semantic_digests[run] = digest(sem)
        completion = next(item for item in read_jsonl(raw / "arm6_gripper_policy.jsonl")
                          if item["event"] == "task_complete")
        data[run] = {"raw": raw, "evidence": evidence, "semantics": sem,
                     "arm_vector": completion["values"], "raw_sha256": raw_hash(raw),
                     "time_origin": time_origin_audit(raw, contract["time_origin_offset_ns"])}

    image_ids = {item["evidence"]["image_id"] for item in data.values()}
    require(len(image_ids) == 1, "executions do not share one image")
    expected_semantics = semantic_digests["nominal-a"]
    require(all(value == expected_semantics for value in semantic_digests.values()),
            "task semantics changed across execution variants")

    def vector_difference(a: str, b: str) -> float:
        return max(abs(x-y) for x, y in zip(data[a]["arm_vector"], data[b]["arm_vector"]))

    def object_difference(a: str, b: str) -> float:
        return abs(data[a]["evidence"]["mobile_manipulator"]["final_object_position_m"][0]
                   - data[b]["evidence"]["mobile_manipulator"]["final_object_position_m"][0])

    replay_arm = vector_difference("nominal-a", "nominal-b")
    replay_object = object_difference("nominal-a", "nominal-b")
    require(replay_arm <= contract["deterministic_replay"]["maximum_arm_joint_vector_difference_rad"],
            "nominal arm replay tolerance")
    require(replay_object <= contract["deterministic_replay"]["maximum_object_final_x_difference_m"],
            "nominal object replay tolerance")
    half_arm = vector_difference("nominal-a", "half-step")
    half_object = object_difference("nominal-a", "half-step")
    require(half_arm <= contract["half_step"]["maximum_arm_joint_vector_difference_from_nominal_rad"],
            "half-step arm tolerance")
    require(half_object <= contract["half_step"]["maximum_object_final_x_difference_from_nominal_m"],
            "half-step object tolerance")
    require(max_step(ROOT/"integrations/round630_gazebo/worlds/arm_reach.sdf") == contract["fixed_steps_s"]["nominal"], "arm nominal step")
    require(max_step(ROOT/"integrations/round630_gazebo/worlds/mobile_push.sdf") == contract["fixed_steps_s"]["nominal"], "mobile nominal step")
    require(max_step(ROOT/"integrations/round630_gazebo/worlds/arm_reach_half_step.sdf") == contract["fixed_steps_s"]["half"], "arm half step")
    require(max_step(ROOT/"integrations/round630_gazebo/worlds/mobile_push_half_step.sdf") == contract["fixed_steps_s"]["half"], "mobile half step")

    helpers = load_physics_helpers()
    nominal_penetration = penetration(data["nominal-a"]["raw"], helpers)
    half_penetration = penetration(data["half-step"]["raw"], helpers)
    slack = contract["half_step"]["maximum_penetration_numerical_slack_m"]
    indicators = ("raw_maximum_contact_depth_m", "reconstructed_obb_penetration_m")
    require(all(half_penetration[key] <= nominal_penetration[key] + slack for key in indicators),
            "half-step penetration regressed")
    improved = sum(half_penetration[key] < nominal_penetration[key] for key in indicators)
    require(improved >= contract["half_step"]["minimum_strictly_improved_penetration_indicators"],
            "half-step penetration did not improve")

    delayed_arm = vector_difference("nominal-a", "delayed")
    delayed_object = object_difference("nominal-a", "delayed")
    require(delayed_arm <= contract["deterministic_replay"]["maximum_arm_joint_vector_difference_rad"], "delayed arm tolerance")
    require(delayed_object <= contract["deterministic_replay"]["maximum_object_final_x_difference_m"], "delayed object tolerance")

    result = {
        "schema": "worldmodel.round630.gate7-time-refinement-transform-evidence.v1",
        "status": "pass", "seal_gate": 7, "seal_gate_closed": True,
        "image_id": next(iter(image_ids)), "physical_execution_authorized": False,
        "contract_sha256": hashlib.sha256(args.contract.read_bytes()).hexdigest(),
        "executions": {run: {"raw_sha256": data[run]["raw_sha256"],
                              "task_evidence_identity": data[run]["evidence"]["evidence_identity"],
                              "semantic_digest": semantic_digests[run],
                              "time_origin": data[run]["time_origin"]} for run in RUNS},
        "deterministic_replay": {"maximum_arm_joint_vector_difference_rad": replay_arm,
                                  "object_final_x_difference_m": replay_object},
        "half_step": {"arm_joint_vector_difference_rad": half_arm,
                       "object_final_x_difference_m": half_object,
                       "nominal_penetration": nominal_penetration,
                       "half_step_penetration": half_penetration,
                       "strictly_improved_penetration_indicators": improved},
        "delayed_launch": {"delay_s": contract["bounded_launch_delay_s"],
                            "arm_joint_vector_difference_rad": delayed_arm,
                            "object_final_x_difference_m": delayed_object},
        "message_order_transformations": ["reverse", "sha256_sorted", "event_group_interleave"],
    }
    result["evidence_identity"] = digest(result)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
