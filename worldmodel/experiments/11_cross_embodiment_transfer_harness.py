"""Round 11 Gauntlet: cross-embodiment transfer and an external simulator boundary."""

from __future__ import annotations

import inspect
import json
import math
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
    ContractValidationError,
    DEFAULT_EMBODIMENT_FAMILIES,
    EmbodimentFamilySpec,
    ExternalSimulatorAdapter,
    ReplayDataset,
    evaluate_embodiment_model,
    fit_embodiment_model,
    generate_transfer_benchmark,
    load_dataset,
    load_embodiment_checkpoint,
    save_dataset,
    save_embodiment_checkpoint,
    select_embodiment_model,
    steps_for,
    transfer_feature_vector,
)
from worldmodel.src.learning import _position  # noqa: E402

CONFIG = json.loads((ROOT / "configs" / "round11_transfer.json").read_text(encoding="utf-8"))
EVIDENCE_PATH = ROOT / "data" / "round-11-cross-embodiment-transfer.json"
DATASET_PATH = ROOT / CONFIG["dataset_directory"]
CHECKPOINT_PATH = ROOT / CONFIG["checkpoint"]
SOURCE = tuple(CONFIG["source_embodiments"])
TARGET = CONFIG["target_embodiment"]


@dataclass(frozen=True)
class CaseResult:
    name: str
    passed: bool
    evidence: dict[str, Any]
    error: str | None = None


def check_dataset() -> dict[str, Any]:
    trajectories, manifest = generate_transfer_benchmark()
    replay = ReplayDataset(trajectories, manifest)
    save_dataset(DATASET_PATH, trajectories, manifest)
    loaded = load_dataset(DATASET_PATH)
    second, second_manifest = generate_transfer_benchmark()
    changed, changed_manifest = generate_transfer_benchmark(seed=1104)
    assert manifest.record_sha256 == second_manifest.record_sha256
    assert manifest.record_sha256 != changed_manifest.record_sha256
    assert len(trajectories) == 108 and sum(len(t.steps) for t in trajectories) == 1289
    assert loaded.manifest.record_sha256 == manifest.record_sha256
    split_sets = {name: set(ids) for name, ids in manifest.split_episode_ids.items()}
    assert not (split_sets["train"] & split_sets["validation"] | split_sets["train"] & split_sets["test"] | split_sets["validation"] & split_sets["test"])
    coverage = {}
    for split in split_sets:
        coverage[split] = sorted({(t.steps[0].embodiment.embodiment_id, t.task_family) for t in replay.trajectories(split)})
        assert len(coverage[split]) == 6
    return {"episodes": len(trajectories), "steps": sum(len(t.steps) for t in trajectories), "sha256": manifest.record_sha256, "split_counts": {k: len(v) for k, v in split_sets.items()}, "family_task_coverage": coverage}


def _replay() -> ReplayDataset:
    return load_dataset(DATASET_PATH)


def check_zero_shot() -> dict[str, Any]:
    replay = _replay()
    train, validation, test = (steps_for(replay, split, SOURCE if split != "test" else (TARGET,)) for split in ("train", "validation", "test"))
    assert TARGET not in {s.embodiment.embodiment_id for s in train + validation}
    unconditioned, un_trace = select_embodiment_model(train, validation, conditioned=False, dataset_sha256=replay.manifest.record_sha256, ridge_candidates=CONFIG["ridge_candidates"])
    conditioned, trace = select_embodiment_model(train, validation, conditioned=True, dataset_sha256=replay.manifest.record_sha256, ridge_candidates=CONFIG["ridge_candidates"])
    plain = evaluate_embodiment_model(unconditioned, test)
    zero = evaluate_embodiment_model(conditioned, test)
    ratio = zero["rmse_m"] / plain["rmse_m"]
    assert zero["rmse_m"] <= CONFIG["pass_thresholds"]["maximum_zero_shot_rmse_m"]
    assert ratio <= CONFIG["pass_thresholds"]["maximum_conditioned_to_unconditioned_ratio"]
    save_embodiment_checkpoint(CHECKPOINT_PATH, conditioned, training={"source_embodiments": SOURCE, "target_embodiment_excluded": TARGET, "selection_split": "source-validation"})
    return {"source_train_steps": len(train), "source_validation_steps": len(validation), "frozen_target_test_steps": len(test), "unconditioned": plain, "conditioned_zero_shot": zero, "conditioned_to_unconditioned_ratio": ratio, "selected_lambda": conditioned.ridge_lambda, "selection_trace": trace, "unconditioned_selection_trace": un_trace}


def check_no_hidden_leakage() -> dict[str, Any]:
    step = steps_for(_replay(), "test", (TARGET,))[0]
    original = transfer_feature_vector(step)
    changed = replace(step, execution_metadata={**step.execution_metadata, "contact_efficiency": 999.0})
    assert (original == transfer_feature_vector(changed)).all()
    source = inspect.getsource(transfer_feature_vector)
    assert "execution_metadata" not in source and "contact_efficiency" not in source
    return {"feature_count": len(original), "hidden_parameter": "contact_efficiency", "feature_invariant_under_hidden_parameter_mutation": True}


def _interleaved(trajectories: tuple[Any, ...]) -> list[Any]:
    reach = [t for t in trajectories if t.task_family == "reach"]
    push = [t for t in trajectories if t.task_family == "push"]
    result = []
    for index in range(max(len(reach), len(push))):
        if index < len(push): result.append(push[index])
        if index < len(reach): result.append(reach[index])
    return result


def check_adaptation_and_specialist() -> dict[str, Any]:
    replay = _replay(); sha = replay.manifest.record_sha256
    source_train = steps_for(replay, "train", SOURCE)
    source_val = steps_for(replay, "validation", SOURCE)
    target_test = steps_for(replay, "test", (TARGET,))
    zero, _ = select_embodiment_model(source_train, source_val, conditioned=True, dataset_sha256=sha, ridge_candidates=CONFIG["ridge_candidates"])
    target_train = steps_for(replay, "train", (TARGET,)); target_val = steps_for(replay, "validation", (TARGET,))
    specialist, _ = select_embodiment_model(target_train, target_val, conditioned=True, dataset_sha256=sha, ridge_candidates=CONFIG["ridge_candidates"])
    target_episodes = _interleaved(tuple(t for t in replay.trajectories("train") if t.steps[0].embodiment.embodiment_id == TARGET))
    curve = []
    for count in CONFIG["adaptation_episode_counts"]:
        added = tuple(s for t in target_episodes[:count] for s in t.steps)
        model = fit_embodiment_model(source_train + added, ridge_lambda=zero.ridge_lambda, conditioned=True, dataset_sha256=sha)
        curve.append({"target_episodes": count, **evaluate_embodiment_model(model, target_test)})
    assert curve[1]["rmse_m"] < curve[0]["rmse_m"]
    assert curve[-1]["rmse_m"] / curve[0]["rmse_m"] <= CONFIG["pass_thresholds"]["maximum_fully_adapted_to_zero_shot_ratio"]
    assert curve[3]["rmse_m"] > curve[2]["rmse_m"]  # retained negative result
    return {"specialist_oracle_reference": evaluate_embodiment_model(specialist, target_test), "adaptation_curve": curve, "fully_adapted_to_zero_shot_ratio": curve[-1]["rmse_m"] / curve[0]["rmse_m"], "non_monotonic_observation": "four episodes were worse than two"}


def check_external_process() -> dict[str, Any]:
    replay = _replay(); maximum = 0.0; cases = []
    for family in [s.embodiment_id for s in DEFAULT_EMBODIMENT_FAMILIES]:
        for task in ("reach", "push"):
            trajectory = next(t for t in replay.trajectories("test") if t.task_family == task and t.steps[0].embodiment.embodiment_id == family)
            adapter = ExternalSimulatorAdapter(ROOT / CONFIG["external_simulator"])
            try:
                response = adapter.start(trajectory.steps[0]); assert response["protocol"] == "worldmodel-planar-jsonl/1.0"
                for step in trajectory.steps[:5]:
                    state = adapter.step(step.action)
                    for entity in ("robot", "object") if task == "push" else ("robot",):
                        maximum = max(maximum, math.dist(_position(state, entity), _position(step.next_state, entity)))
            finally: adapter.close()
            cases.append(f"{family}/{task}")
    script = (ROOT / CONFIG["external_simulator"]).read_text(encoding="utf-8")
    lowered_script = script.lower()
    assert "import worldmodel" not in lowered_script and "from worldmodel" not in lowered_script
    assert maximum <= CONFIG["pass_thresholds"]["maximum_external_state_error_m"]
    return {"cases": cases, "steps_per_case": 5, "maximum_state_error_m": maximum, "process_isolated": True, "third_party_or_real_hardware": False}


def check_fail_closed() -> dict[str, Any]:
    step = steps_for(_replay(), "test", (TARGET,))[0]
    adapter = ExternalSimulatorAdapter(ROOT / CONFIG["external_simulator"])
    try:
        adapter.start(step)
        unsafe = replace(step.action, parameters={**step.action.parameters, "velocity": replace(step.action.parameters["velocity"], value=(9.0, 0.0))})
        try: adapter.step(unsafe)
        except ContractValidationError: rejected = True
        else: rejected = False
    finally: adapter.close()
    assert rejected
    return {"overspeed_action_rejected": rejected}


def check_checkpoint() -> dict[str, Any]:
    replay = _replay(); model = load_embodiment_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256=replay.manifest.record_sha256)
    step = steps_for(replay, "test", (TARGET,))[0]
    before = model.predict_position(step)
    loaded = load_embodiment_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256=replay.manifest.record_sha256)
    assert before == loaded.predict_position(step)
    try: load_embodiment_checkpoint(CHECKPOINT_PATH, expected_dataset_sha256="0" * 64)
    except ContractValidationError: lineage_rejected = True
    else: lineage_rejected = False
    assert lineage_rejected
    return {"parameter_count": model.parameter_count, "prediction_roundtrip_exact": True, "wrong_lineage_rejected": True}


def check_invalid_specs() -> dict[str, Any]:
    rejected = 0
    for thunk in (lambda: EmbodimentFamilySpec("bad", 1, 1, .99, .02), lambda: generate_transfer_benchmark(families=DEFAULT_EMBODIMENT_FAMILIES[:2]), lambda: generate_transfer_benchmark(families=(DEFAULT_EMBODIMENT_FAMILIES[0], DEFAULT_EMBODIMENT_FAMILIES[0], DEFAULT_EMBODIMENT_FAMILIES[2]))):
        try: thunk()
        except ContractValidationError: rejected += 1
    assert rejected == 3
    return {"invalid_cases_rejected": rejected}


CASES: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (("dataset", check_dataset), ("zero_shot", check_zero_shot), ("hidden_leakage", check_no_hidden_leakage), ("adaptation", check_adaptation_and_specialist), ("external_process", check_external_process), ("fail_closed", check_fail_closed), ("checkpoint", check_checkpoint), ("invalid_specs", check_invalid_specs))


def main() -> int:
    results = []
    for name, case in CASES:
        try: results.append(CaseResult(name, True, case()))
        except Exception as error: results.append(CaseResult(name, False, {}, f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload = {"round": 11, "experiment_id": CONFIG["experiment_id"], "generated_at": datetime.now(timezone.utc).isoformat(), "passed": sum(r.passed for r in results), "total": len(results), "project_complete": False, "claims": {"supported": "synthetic cross-embodiment transfer and process-boundary equivalence", "not_supported": ["sim-to-real transfer", "third-party simulator integration", "real-hardware validation"]}, "cases": [r.__dict__ for r in results]}
    EVIDENCE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["passed"] == payload["total"] else 1


if __name__ == "__main__": raise SystemExit(main())
