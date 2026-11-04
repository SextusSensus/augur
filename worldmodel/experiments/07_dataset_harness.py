"""Round 07 Gauntlet: trajectory data, splits, replay, and baselines."""

from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    Action,
    ContractValidationError,
    DatasetManifest,
    Dimension,
    Quantity,
    ReplayDataset,
    TrajectoryStep,
    analytical_baseline,
    evaluate_position_baseline,
    generate_benchmark,
    load_dataset,
    persistence_baseline,
    save_dataset,
)


OUTPUT_DIRECTORY = ROOT / "data" / "round-07-planar-v0_1"
EVIDENCE_PATH = ROOT / "data" / "round-07-dataset.json"


@dataclass(frozen=True)
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "evidence": self.evidence, "error": self.error}


TRAJECTORIES, MANIFEST = generate_benchmark()
REPLAY = ReplayDataset(TRAJECTORIES, MANIFEST)


def check_schema_and_roundtrip() -> dict[str, Any]:
    save_dataset(OUTPUT_DIRECTORY, TRAJECTORIES, MANIFEST)
    restored = load_dataset(OUTPUT_DIRECTORY)
    assert restored.manifest == MANIFEST
    assert restored.steps("train") == REPLAY.steps("train")
    required_metadata = {"source_kind", "software_version", "configuration_id", "random_seed", "control_dt_s"}
    assert all(required_metadata <= set(step.execution_metadata) for split in ("train", "validation", "test") for step in restored.steps(split))
    card = """# WorldModel Planar Reach/Push Dataset Card

Version: 0.1.0

Purpose: deterministic structured-state training/evaluation substrate for action-conditioned reach and push dynamics.

Contents: canonical observations, states, actions, embodiment descriptions, goals, constraints, outcomes, masks, quality flags, seeds, timing, and provenance.

Splits: frozen at whole-episode granularity. Train, validation, and test episode identifiers are stored in `manifest.json`.

License: CC-BY-4.0.

Limitations: synthetic planar point dynamics; simplified scalar push contact; no real-robot or sim-to-real evidence; observation noise is illustrative rather than sensor-calibrated.
"""
    (OUTPUT_DIRECTORY / "DATASET_CARD.md").write_text(card, encoding="utf-8")
    return {
        "episode_count": len(TRAJECTORIES),
        "step_count": sum(len(item.steps) for item in TRAJECTORIES),
        "schema_id": MANIFEST.schema_id,
        "record_sha256": MANIFEST.record_sha256,
        "artifacts": ["records.json", "manifest.json", "DATASET_CARD.md"],
    }


def check_determinism_and_seed_sensitivity() -> dict[str, Any]:
    repeated_records, repeated_manifest = generate_benchmark()
    changed_records, changed_manifest = generate_benchmark(seed=704)
    assert repeated_manifest.record_sha256 == MANIFEST.record_sha256
    assert repeated_records == TRAJECTORIES
    assert changed_manifest.record_sha256 != MANIFEST.record_sha256
    assert changed_records != TRAJECTORIES
    return {
        "seed": MANIFEST.random_seed,
        "repeat_sha256": repeated_manifest.record_sha256,
        "changed_seed": changed_manifest.random_seed,
        "changed_sha256": changed_manifest.record_sha256,
    }


def check_split_isolation_and_coverage() -> dict[str, Any]:
    split_sets = {name: set(MANIFEST.split_episode_ids[name]) for name in ("train", "validation", "test")}
    assert not (split_sets["train"] & split_sets["validation"])
    assert not (split_sets["train"] & split_sets["test"])
    assert not (split_sets["validation"] & split_sets["test"])
    coverage: dict[str, list[str]] = {}
    for split in split_sets:
        task_families = sorted({trajectory.task_family for trajectory in REPLAY.trajectories(split)})
        assert task_families == ["push", "reach"]
        coverage[split] = task_families
    leaked = dict(MANIFEST.split_episode_ids)
    leaked["test"] = leaked["test"] + (leaked["train"][0],)
    try:
        replace(MANIFEST, split_episode_ids=leaked)
    except ContractValidationError as error:
        rejection = str(error)
    else:
        raise AssertionError("cross-split episode leakage was accepted")
    return {"episode_counts": {name: len(values) for name, values in split_sets.items()}, "task_coverage": coverage, "leakage_rejection": rejection}


def check_units_frames_and_timing_fail_closed() -> dict[str, Any]:
    step = REPLAY.steps("train")[0]
    velocity = step.action.parameters["velocity"]
    assert isinstance(velocity, Quantity)
    wrong_frame = replace(velocity, frame="robot-base")
    wrong_action = replace(step.action, parameters={**step.action.parameters, "velocity": wrong_frame})
    invalid_builders: dict[str, Callable[[], TrajectoryStep]] = {
        "frame_mismatch": lambda: replace(step, action=wrong_action),
        "untyped_velocity": lambda: replace(step, action=replace(step.action, parameters={**step.action.parameters, "velocity": [0.1, 0.0]})),
        "timing_mismatch": lambda: replace(step, execution_metadata={**step.execution_metadata, "control_dt_s": 0.2}),
    }
    rejected: dict[str, str] = {}
    for name, builder in invalid_builders.items():
        try:
            builder()
        except ContractValidationError as error:
            rejected[name] = str(error)
        else:
            raise AssertionError(f"{name} was accepted")
    return {"rejected": rejected, "canonical_frame": step.embodiment.action_frame, "velocity_unit": velocity.unit}


def check_checksum_tampering_fails() -> dict[str, Any]:
    bad_digest = "0" * 64 if MANIFEST.record_sha256 != "0" * 64 else "1" * 64
    corrupted = replace(MANIFEST, record_sha256=bad_digest)
    try:
        ReplayDataset(TRAJECTORIES, corrupted)
    except ContractValidationError as error:
        return {"rejection": str(error), "expected_sha256": MANIFEST.record_sha256, "tampered_sha256": bad_digest}
    raise AssertionError("tampered manifest checksum was accepted")


def check_replay_is_split_aware_and_reproducible() -> dict[str, Any]:
    first = REPLAY.sample("train", 10, seed=91)
    repeated = REPLAY.sample("train", 10, seed=91)
    changed = REPLAY.sample("train", 10, seed=92)
    assert first == repeated
    assert first != changed
    assert all(step.episode_id in MANIFEST.split_episode_ids["train"] for step in first)
    try:
        REPLAY.steps("development")
    except ContractValidationError as error:
        rejection = str(error)
    else:
        raise AssertionError("unknown replay split was accepted")
    return {"sample_ids": [f"{step.episode_id}:{step.step_index}" for step in first], "unknown_split_rejection": rejection}


def check_scenario_variation_and_partial_observation() -> dict[str, Any]:
    all_steps = tuple(step for trajectory in TRAJECTORIES for step in trajectory.steps)
    flags = {flag for step in all_steps for flag in step.quality_flags}
    sources = {step.execution_metadata["source_kind"] for step in all_steps}
    action_vectors = {
        tuple(step.action.parameters["velocity"].si_value())
        for step in all_steps
        if isinstance(step.action.parameters["velocity"], Quantity)
    }
    assert {"partial_observation", "noisy_observation", "intervention"} <= flags
    assert sources == {"physical", "virtual"}
    assert len(action_vectors) > 100
    assert any(step.observation.missing_fields and step.observation.uncertainties for step in all_steps)
    noisy_steps = [step for step in all_steps if "noisy_observation" in step.quality_flags and not step.observation.missing_fields]
    assert any(step.observation.entities != step.prior_state.entities for step in noisy_steps)
    return {"quality_flags": sorted(flags), "source_kinds": sorted(sources), "unique_action_vectors": len(action_vectors)}


def check_baselines_share_frozen_splits() -> dict[str, Any]:
    results: dict[str, Any] = {}
    for split in ("train", "validation", "test"):
        persistence = evaluate_position_baseline(REPLAY, split, persistence_baseline)
        analytical = evaluate_position_baseline(REPLAY, split, analytical_baseline)
        assert persistence["step_count"] == analytical["step_count"] > 0
        assert analytical["rmse_m"] < persistence["rmse_m"]
        assert analytical["task_rmse_m"]["reach"] < 1e-12
        assert analytical["task_rmse_m"]["push"] > 0.0
        results[split] = {"persistence": persistence, "analytical": analytical}
    return {
        "objective": "one-step controlled-entity position RMSE in meters",
        "interpretation": "The analytical prior is exact for reach and intentionally misspecified for variable-efficiency push.",
        "results": results,
    }


def run_case(name: str, function: Callable[[], dict[str, Any]]) -> CaseResult:
    try:
        return CaseResult(name=name, passed=True, evidence=function())
    except Exception as error:
        return CaseResult(name=name, passed=False, evidence={}, error="".join(traceback.format_exception_only(type(error), error)).strip())


def main() -> int:
    checks = (
        ("schema_roundtrip_and_dataset_card", check_schema_and_roundtrip),
        ("determinism_and_seed_sensitivity", check_determinism_and_seed_sensitivity),
        ("episode_split_isolation_and_task_coverage", check_split_isolation_and_coverage),
        ("units_frames_and_timing_fail_closed", check_units_frames_and_timing_fail_closed),
        ("checksum_tampering_fails", check_checksum_tampering_fails),
        ("replay_sampling_is_reproducible", check_replay_is_split_aware_and_reproducible),
        ("scenario_variation_and_partial_observation", check_scenario_variation_and_partial_observation),
        ("baselines_share_frozen_splits", check_baselines_share_frozen_splits),
    )
    results = [run_case(name, function) for name, function in checks]
    report = {
        "schema_version": "1.0",
        "round": "07",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "capability": "dataset-benchmark-replay-and-baseline-substrate",
        "checks": [result.to_dict() for result in results],
        "summary": {"passed": sum(result.passed for result in results), "total": len(results)},
        "claim_boundary": "Reproducible synthetic data infrastructure only; no learned model, real physics, or deployment claim.",
    }
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(f"{'PASS' if result.passed else 'FAIL'} {result.name}{'' if result.error is None else ': ' + result.error}")
    print(f"ROUND_07: {report['summary']['passed']}/{report['summary']['total']} PASS")
    print(f"EVIDENCE: {EVIDENCE_PATH}")
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
