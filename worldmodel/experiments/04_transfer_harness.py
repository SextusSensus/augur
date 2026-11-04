"""Round 04 Gauntlet harness for physical/virtual adapter transfer."""

from __future__ import annotations

import ast
import json
import sys
import traceback
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable


WORLD_MODEL_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = WORLD_MODEL_ROOT.parent
if str(WORLD_MODEL_ROOT) not in sys.path:
    sys.path.insert(0, str(WORLD_MODEL_ROOT))

from src import (  # noqa: E402
    Action,
    Adapter,
    AdapterMappingError,
    CandidatePlanner,
    Dimension,
    Observation,
    Quantity,
    State,
    StructuredPhysicalAdapter,
    StructuredVirtualAdapter,
    Task,
    canonical_task_signature,
)


@dataclass
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def physical_payload() -> dict[str, Any]:
    return {
        "hardware_id": "bench-arm-physical",
        "sensor_packet": {
            "source": "joint-state-bridge",
            "monotonic_time_ms": 1000.0,
            "sequence": 42,
            "confidence": 0.95,
            "robot_id": "robot-01",
            "tracked_object_id": "block-01",
            "object_position_mm": [0.0, 0.0],
            "position_uncertainty_mm": 10.0,
        },
        "safety_limits": {
            "forbidden_minimum_mm": [700.0, -100.0],
            "forbidden_maximum_mm": [800.0, 100.0],
        },
        "task": {"target_mm": [1000.0, 0.0], "tolerance_mm": 10.0},
    }


def virtual_payload() -> dict[str, Any]:
    return {
        "environment_id": "bench-world-virtual",
        "simulation_snapshot": {
            "source": "deterministic-simulator",
            "tick": 50,
            "step_seconds": 0.02,
            "confidence": 0.95,
            "actor_id": "robot-01",
            "object_id": "block-01",
            "object_position_m": [0.0, 0.0],
            "position_uncertainty_m": 0.01,
        },
        "rules": {
            "forbidden_minimum_m": [0.7, -0.1],
            "forbidden_maximum_m": [0.8, 0.1],
        },
        "task": {"target_m": [1.0, 0.0], "tolerance_m": 0.01},
    }


def action(action_id: str, displacement_m: float, cost: float) -> Action:
    return Action(
        action_id=action_id,
        actor_id="robot-01",
        verb="translate",
        target_ids=("block-01",),
        parameters={
            "displacement": Quantity(
                name="command_displacement",
                value=(displacement_m, 0.0),
                unit="m",
                dimension=Dimension.LENGTH,
                frame="world",
            ),
            "duration": Quantity(
                name="command_duration",
                value=1.0,
                unit="s",
                dimension=Dimension.TIME,
            ),
        },
        preconditions=("capability:translate",),
        expected_cost=cost,
        expected_risk=0.0,
    )


def candidate_actions() -> tuple[Action, ...]:
    return (
        action("short", 0.2, 0.02),
        action("preferred", 0.4, 0.05),
        action("unsafe", 0.75, 0.01),
    )


def contexts() -> tuple[Any, Any]:
    physical = StructuredPhysicalAdapter().from_external(physical_payload())
    virtual = StructuredVirtualAdapter().from_external(virtual_payload())
    return physical, virtual


def check_shared_contract_mapping() -> dict[str, Any]:
    physical, virtual = contexts()
    physical_types = {
        "adapter": type(physical.adapter).__name__,
        "observation": type(physical.observation).__name__,
        "state": type(physical.state).__name__,
        "task": type(physical.task).__name__,
    }
    virtual_types = {
        "adapter": type(virtual.adapter).__name__,
        "observation": type(virtual.observation).__name__,
        "state": type(virtual.state).__name__,
        "task": type(virtual.task).__name__,
    }
    assert physical_types == virtual_types == {
        "adapter": "Adapter",
        "observation": "Observation",
        "state": "State",
        "task": "Task",
    }
    physical_signature = canonical_task_signature(physical)
    virtual_signature = canonical_task_signature(virtual)
    assert physical_signature == virtual_signature
    matching_fields = sum(
        physical_signature[key] == virtual_signature[key] for key in physical_signature
    )
    consistency = matching_fields / len(physical_signature)
    assert consistency == 1.0
    return {
        "physical_types": physical_types,
        "virtual_types": virtual_types,
        "physical_signature": physical_signature,
        "virtual_signature": virtual_signature,
        "semantic_field_consistency": consistency,
    }


def check_metadata_preservation() -> dict[str, Any]:
    physical, virtual = contexts()
    assert physical.observation.source == "joint-state-bridge"
    assert virtual.observation.source == "deterministic-simulator"
    assert physical.observation.timestamp == virtual.observation.timestamp == 1.0
    assert physical.observation.confidence == virtual.observation.confidence == 0.95
    physical_metadata = physical.observation.adapter_metadata
    virtual_metadata = virtual.observation.adapter_metadata
    assert physical_metadata["environment"] == "bench-arm-physical"
    assert virtual_metadata["environment"] == "bench-world-virtual"
    assert physical_metadata["source_metadata"]["source_units"] == {
        "length": "mm",
        "time": "ms",
    }
    assert virtual_metadata["source_metadata"]["source_units"] == {
        "length": "m",
        "time": "simulation_step",
    }
    assert physical_metadata["source_metadata"]["sequence"] == 42.0
    assert virtual_metadata["source_metadata"]["tick"] == 50.0
    return {
        "physical": physical_metadata,
        "virtual": virtual_metadata,
        "canonical_timestamp_s": 1.0,
        "canonical_confidence": 0.95,
    }


def check_same_core_decision() -> dict[str, Any]:
    physical, virtual = contexts()
    planner = CandidatePlanner()
    actions = candidate_actions()
    physical_decision = planner.decide(physical.state, physical.task, actions)
    virtual_decision = planner.decide(virtual.state, virtual.task, actions)
    assert physical_decision.selected_action_id == "preferred"
    assert virtual_decision.selected_action_id == physical_decision.selected_action_id
    physical_summary = [
        (
            future.action.action_id,
            future.disposition.value,
            future.goal_distance_si,
            future.score,
        )
        for future in physical_decision.candidates
    ]
    virtual_summary = [
        (
            future.action.action_id,
            future.disposition.value,
            future.goal_distance_si,
            future.score,
        )
        for future in virtual_decision.candidates
    ]
    assert physical_summary == virtual_summary
    return {
        "shared_planner_type": type(planner).__name__,
        "physical_selected": physical_decision.selected_action_id,
        "virtual_selected": virtual_decision.selected_action_id,
        "physical_candidate_summary": physical_summary,
        "virtual_candidate_summary": virtual_summary,
        "identical_core_results": True,
    }


def check_action_translation() -> dict[str, Any]:
    physical_adapter = StructuredPhysicalAdapter()
    virtual_adapter = StructuredVirtualAdapter()
    physical, _ = contexts()
    decision = CandidatePlanner().decide(
        physical.state, physical.task, candidate_actions()
    )
    assert decision.selected_future is not None
    selected = decision.selected_future.action
    physical_request = physical_adapter.to_external_action(selected)
    virtual_request = virtual_adapter.to_external_action(selected)
    assert physical_request["source_action_id"] == virtual_request["source_action_id"]
    assert physical_request["canonical_semantics"] == virtual_request["canonical_semantics"]
    assert physical_request["displacement_mm"] == [400.0, 0.0]
    assert physical_request["duration_ms"] == 1000.0
    assert virtual_request["delta_m"] == [0.4, 0.0]
    assert virtual_request["duration_seconds"] == 1.0
    return {
        "canonical_action": selected.to_dict(),
        "physical_request": physical_request,
        "virtual_request": virtual_request,
        "semantics_preserved": True,
    }


def check_nested_serialization() -> dict[str, Any]:
    physical, virtual = contexts()
    restored: dict[str, dict[str, bool]] = {}
    for label, context in (("physical", physical), ("virtual", virtual)):
        restored[label] = {}
        for value in (
            context.adapter,
            context.observation,
            context.state,
            context.task,
        ):
            encoded = json.dumps(value.to_dict(), allow_nan=False, sort_keys=True)
            rebuilt = type(value).from_dict(json.loads(encoded))
            restored[label][type(value).__name__] = rebuilt == value
            assert rebuilt == value
    return {"round_trips": restored}


def check_invalid_payloads() -> dict[str, Any]:
    rejected: list[str] = []
    physical = StructuredPhysicalAdapter()
    virtual = StructuredVirtualAdapter()
    invalid_physical = physical_payload()
    invalid_physical["sensor_packet"] = {
        **invalid_physical["sensor_packet"],
        "object_position_mm": [0.0],
    }
    invalid_virtual = virtual_payload()
    invalid_virtual["simulation_snapshot"] = {
        **invalid_virtual["simulation_snapshot"],
        "step_seconds": 0.0,
    }
    invalid_confidence = virtual_payload()
    invalid_confidence["simulation_snapshot"] = {
        **invalid_confidence["simulation_snapshot"],
        "confidence": 1.2,
    }
    for label, adapter, payload in (
        ("physical vector length", physical, invalid_physical),
        ("virtual zero time step", virtual, invalid_virtual),
        ("invalid confidence", virtual, invalid_confidence),
    ):
        try:
            adapter.from_external(payload)
        except AdapterMappingError:
            rejected.append(label)
        else:
            raise AssertionError(f"invalid adapter payload accepted: {label}")

    untyped_action = Action(
        action_id="untyped",
        actor_id="robot-01",
        verb="translate",
        target_ids=("block-01",),
        parameters={"displacement": [0.1, 0.0], "duration": 1.0},
    )
    try:
        physical.to_external_action(untyped_action)
    except AdapterMappingError:
        rejected.append("untyped action output")
    else:
        raise AssertionError("adapter translated an untyped action")
    return {"rejected": rejected}


def check_adapter_boundary() -> dict[str, Any]:
    path = WORLD_MODEL_ROOT / "src" / "adapters.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    forbidden_modules: list[str] = []
    forbidden_imported_names: list[str] = []
    forbidden_methods: list[str] = []
    forbidden_calls: list[str] = []
    reasoning_names = {
        "CandidatePlanner",
        "KinematicTransitionModel",
        "ConstraintEvaluator",
        "PlanningWeights",
    }
    method_names = {"plan", "predict", "evaluate", "score", "select", "train"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module and node.module.endswith("planning"):
                forbidden_modules.append(node.module)
            for alias in node.names:
                if alias.name in reasoning_names:
                    forbidden_imported_names.append(alias.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name in method_names:
                forbidden_methods.append(node.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {"decide", "predict", "evaluate"}:
                forbidden_calls.append(node.func.attr)
    assert not forbidden_modules
    assert not forbidden_imported_names
    assert not forbidden_methods
    assert not forbidden_calls
    descriptors = (
        StructuredPhysicalAdapter().descriptor,
        StructuredVirtualAdapter().descriptor,
    )
    assert all(
        descriptor.metadata["reasoning_owner"] == "worldmodel core"
        for descriptor in descriptors
    )
    return {
        "forbidden_modules": forbidden_modules,
        "forbidden_imported_names": forbidden_imported_names,
        "forbidden_methods": forbidden_methods,
        "forbidden_reasoning_calls": forbidden_calls,
        "descriptors": [descriptor.to_dict() for descriptor in descriptors],
        "limitation": (
            "Static boundary checks catch declared coupling, not all possible "
            "semantic shortcuts; mapping equivalence tests provide additional evidence."
        ),
    }


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(
            name=name,
            passed=False,
            evidence={},
            error="".join(traceback.format_exception_only(type(error), error)).strip(),
        )


def main() -> int:
    checks: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
        ("shared_contract_and_semantic_mapping", check_shared_contract_mapping),
        ("adapter_metadata_preservation", check_metadata_preservation),
        ("same_reasoning_core_decision", check_same_core_decision),
        ("external_action_translation", check_action_translation),
        ("nested_contract_serialization", check_nested_serialization),
        ("invalid_payload_rejection", check_invalid_payloads),
        ("adapter_boundary_no_hidden_reasoning", check_adapter_boundary),
    )
    results = [run_case(name, function) for name, function in checks]
    passed = all(result.passed for result in results)
    evidence = {
        "round": "04",
        "name": "Shared Physical And Virtual Transfer",
        "generated_at": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "command": "python worldmodel/experiments/04_transfer_harness.py",
        "status": "PASS" if passed else "FAIL",
        "claim_strength": "measured" if passed else "demonstrated",
        "checks": [
            {
                "name": result.name,
                "passed": result.passed,
                "evidence": result.evidence,
                "error": result.error,
            }
            for result in results
        ],
        "summary": {
            "passed": sum(result.passed for result in results),
            "failed": sum(not result.passed for result in results),
            "total": len(results),
        },
        "proves": [
            "physical and virtual payloads map to the same canonical contract types",
            "equivalent external tasks produce identical canonical semantic signatures",
            "source, environment, time, confidence, units, and adapter metadata are preserved",
            "one shared transition and planning core produces identical candidate results",
            "canonical action semantics survive physical and virtual output translation",
            "malformed payloads and untyped output actions are rejected",
            "adapter source has no declared planning or prediction ownership",
        ],
        "does_not_prove": [
            "real sensor integration or hardware command execution",
            "image, video, tactile, or other raw perception",
            "robust sim-to-real dynamics transfer",
            "arbitrary environment or schema compatibility",
            "learned adaptation or cross-embodiment generalization",
            "collaboration or frontier comparability",
        ],
    }
    path = WORLD_MODEL_ROOT / "data" / "round-04-transfer.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"ROUND_04_STATUS: {evidence['status']}")
    print(f"checks: {evidence['summary']}")
    print(f"evidence: {path.relative_to(REPOSITORY_ROOT)}")
    for result in results:
        print(f"- {'PASS' if result.passed else 'FAIL'}: {result.name}")
        if result.error:
            print(f"  {result.error}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

