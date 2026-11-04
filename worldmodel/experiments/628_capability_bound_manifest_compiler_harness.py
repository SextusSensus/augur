#!/usr/bin/env python3
"""Focused deterministic and adversarial Gauntlet for the Round 628 compiler."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]


def load_compiler(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location("round628_compiler", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("compiler load")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "specs" / "round628_variable_embodiments.json")
    parser.add_argument("--compiler", type=Path, default=ROOT / "runtime" / "round628_embodiment_manifest_compiler.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    compiler = load_compiler(args.compiler)
    source = json.loads(args.source.read_text(encoding="utf-8"))
    first = compiler.compile_manifest(source)
    second = compiler.compile_manifest(copy.deepcopy(source))
    require(canonical(first) == canonical(second), "compiler replay changed bytes")
    require(first["physical_execution_authorized"] is False, "compiler exposed authority")
    require(set(first["embodiments"]) == {"arm6_gripper", "mobile_manipulator"}, "compiled embodiments")
    arm = first["embodiments"]["arm6_gripper"]
    mobile = first["embodiments"]["mobile_manipulator"]
    require(len(arm["channels"]) == 7 and len(mobile["channels"]) == 6, "compiled dimensions")
    require(len(arm["vendors"]) == 2 and len(mobile["vendors"]) == 2, "compiled vendors")

    arm_source = source["embodiments"]["arm6_gripper"]
    mutations: dict[str, Callable[[dict[str, Any]], None]] = {
        "frame_cycle": lambda x: x["embodiments"]["arm6_gripper"]["frames"][1].__setitem__("parent", "gripper_frame"),
        "duplicate_frame": lambda x: x["embodiments"]["arm6_gripper"]["frames"][1].__setitem__("name", "arm_base"),
        "disconnected_frame": lambda x: x["embodiments"]["arm6_gripper"]["frames"][1].__setitem__("parent", "missing"),
        "duplicate_channel": lambda x: x["embodiments"]["arm6_gripper"]["channels"][1].__setitem__("name", "shoulder_pan"),
        "invalid_unit": lambda x: x["embodiments"]["arm6_gripper"]["channels"][0].__setitem__("position_unit", "degree"),
        "missing_bound": lambda x: x["embodiments"]["arm6_gripper"]["channels"][0].pop("effort_abs_max"),
        "nonfinite_bound": lambda x: x["embodiments"]["arm6_gripper"]["channels"][0].__setitem__("velocity_abs_max", float("nan")),
        "duplicate_capability": lambda x: x["embodiments"]["arm6_gripper"]["action_capabilities"].append(copy.deepcopy(x["embodiments"]["arm6_gripper"]["action_capabilities"][0])),
        "capability_wrong_unit": lambda x: x["embodiments"]["arm6_gripper"]["action_capabilities"][0].__setitem__("unit", "m"),
        "capability_unknown_channel": lambda x: x["embodiments"]["arm6_gripper"]["action_capabilities"][0]["channels"].append("unknown"),
        "nonbijective_vendor": lambda x: x["embodiments"]["arm6_gripper"]["vendors"]["arm_metric"]["channel_order"].__setitem__(0, "elbow"),
        "vendor_scale_dimension": lambda x: x["embodiments"]["arm6_gripper"]["vendors"]["arm_metric"]["position_scale_to_si"].pop(),
        "invalid_axis_sign": lambda x: x["embodiments"]["arm6_gripper"]["vendors"]["arm_metric"]["axis_sign"].__setitem__(0, 0),
        "duplicate_vendor_identity": lambda x: x["embodiments"]["arm6_gripper"]["vendors"]["arm_legacy"].__setitem__("vendor_id", "arm-metric-v1"),
        "invalid_timing": lambda x: x["timing"].__setitem__("process_timeout_s", 0),
        "physical_authority": lambda x: x["authority"].__setitem__("physical_execution_authorized", True),
    }
    refusals: dict[str, str] = {}
    for name, mutation in mutations.items():
        candidate = copy.deepcopy(source)
        mutation(candidate)
        try:
            compiler.compile_manifest(candidate)
            raise AssertionError(f"{name} accepted")
        except ValueError as error:
            refusals[name] = str(error)
    require(len(refusals) == len(mutations), "fault matrix incomplete")

    reordered = copy.deepcopy(source)
    reordered["embodiments"]["arm6_gripper"]["action_capabilities"].reverse()
    reordered_compiled = compiler.compile_manifest(reordered)
    require(reordered_compiled["embodiments"]["arm6_gripper"]["capabilities"] == arm["capabilities"], "capability enumeration changed semantics")

    result = {
        "embodiments": 2,
        "canonical_channels": {"arm6_gripper": 7, "mobile_manipulator": 6},
        "vendor_layouts": 4,
        "typed_capabilities": len(arm["capabilities"]) + len(mobile["capabilities"]),
        "deterministic_replay": True,
        "compiler_refusals": refusals,
        "capability_order_invariance": True,
        "manifest_identity": first["manifest_identity"],
        "physical_execution_authorized": False,
    }
    evidence = {
        "schema": "worldmodel.round628-manifest-compiler-evidence.v1",
        "status": "pass",
        "results": result,
        "evidence_identity": hashlib.sha256(canonical(result)).hexdigest(),
        "physical_execution_authorized": False,
    }
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round628-manifest-compiler-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
