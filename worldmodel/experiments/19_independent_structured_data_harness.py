"""Round 19 Gauntlet: independently sourced structured robotics data."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.lerobot_adapter import (
    _read_parquet,
    acquire_source,
    build_transitions,
    load_pinned_transitions,
    source_from_config,
    validate_split_episode_ids,
)
from src.vector_dynamics import (
    artifact_sha256,
    canonical_json,
    evaluate,
    persistence_metrics,
    select_model,
)


def _expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except ContractValidationError as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def _mutate(columns: dict[str, list[Any]], key: str) -> dict[str, list[Any]]:
    changed = dict(columns)
    changed[key] = list(columns[key])
    return changed


def _fit_pair(transitions: Any, candidates: list[float]) -> tuple[Any, Any, dict[str, Any]]:
    train = transitions.subset("train")
    validation = transitions.subset("validation")
    test = transitions.subset("test")
    ablated, ablated_trace = select_model(
        train, validation, use_action=False, ridge_candidates=candidates
    )
    conditioned, conditioned_trace = select_model(
        train, validation, use_action=True, ridge_candidates=candidates
    )
    return conditioned, ablated, {
        "persistence": persistence_metrics(test),
        "action_ablated": evaluate(ablated, test),
        "action_conditioned": evaluate(conditioned, test),
        "selection": {
            "action_ablated": ablated_trace,
            "action_conditioned": conditioned_trace,
        },
    }


def run(config_path: Path = ROOT / "configs" / "round19_independent_structured_data.json") -> dict[str, Any]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if set(config) != {
        "schema_version", "source", "cache_path", "ridge_candidates",
        "dynamic_threshold_native", "outputs",
    } or config["schema_version"] != "worldmodel-round19/1.0":
        raise ContractValidationError("invalid Round 19 configuration")
    if config["dynamic_threshold_native"] != 1e-6:
        raise ContractValidationError("dynamic threshold differs from preregistration")
    source = source_from_config(config["source"])
    cache = (config_path.parent / config["cache_path"]).resolve()
    transitions, adapter_report = load_pinned_transitions(source, cache)
    columns = _read_parquet(cache)

    conditioned_a, ablated_a, metrics = _fit_pair(transitions, config["ridge_candidates"])
    conditioned_b, ablated_b, metrics_b = _fit_pair(transitions, config["ridge_candidates"])
    conditioned_digest = artifact_sha256(conditioned_a)
    ablated_digest = artifact_sha256(ablated_a)
    deterministic = (
        conditioned_digest == artifact_sha256(conditioned_b)
        and ablated_digest == artifact_sha256(ablated_b)
        and canonical_json(metrics) == canonical_json(metrics_b)
    )

    persistence = metrics["persistence"]
    ablated = metrics["action_ablated"]
    conditioned = metrics["action_conditioned"]
    gates = {
        "provenance": (
            adapter_report["source_sha256"] == source.sha256
            and adapter_report["source_bytes"] == source.expected_bytes
            and adapter_report["license"] == source.license
            and adapter_report["revision"] == source.revision
        ),
        "schema_and_temporal_continuity": (
            adapter_report["frames"] == source.expected_frames
            and adapter_report["episodes"] == source.expected_episodes
            and adapter_report["transitions"] == source.expected_frames - source.expected_episodes
        ),
        "split_isolation": adapter_report["split_episode_counts"] == {
            "train": 144, "validation": 31, "test": 31
        },
        "reasoning_only": adapter_report["visual_fields_read"] == [],
        "deterministic": deterministic,
        "all_transition_prediction": (
            conditioned["all_rmse_native"] <= persistence["all_rmse_native"]
            and conditioned["all_rmse_native"] <= ablated["all_rmse_native"]
        ),
        "dynamic_transition_prediction": (
            conditioned["dynamic_transitions"] > 0
            and conditioned["dynamic_rmse_native"] < persistence["dynamic_rmse_native"]
            and conditioned["dynamic_rmse_native"] < ablated["dynamic_rmse_native"]
        ),
    }

    negative_cases = []
    with tempfile.TemporaryDirectory(prefix="worldmodel-round19-") as temporary:
        copied = Path(temporary) / "source.parquet"
        copied.write_bytes(cache.read_bytes())
        negative_cases.append(_expect_refusal(
            "wrong_checksum",
            lambda: acquire_source(replace(source, sha256="0" * 64), copied),
        ))
    missing_license = dict(config["source"])
    missing_license["license"] = ""
    negative_cases.append(_expect_refusal(
        "missing_license", lambda: source_from_config(missing_license)
    ))
    malformed = _mutate(columns, "observation.environment_state")
    malformed["observation.environment_state"][0] = [0.0] * 15
    negative_cases.append(_expect_refusal(
        "malformed_vector",
        lambda: build_transitions(malformed, expected_frames=25650, expected_episodes=206, fps=10.0),
    ))
    nonfinite = _mutate(columns, "action")
    nonfinite["action"][0] = [math.nan, 0.0]
    negative_cases.append(_expect_refusal(
        "nonfinite_value",
        lambda: build_transitions(nonfinite, expected_frames=25650, expected_episodes=206, fps=10.0),
    ))
    bad_frame = _mutate(columns, "frame_index")
    bad_frame["frame_index"][1] = 9
    negative_cases.append(_expect_refusal(
        "discontinuous_frame_index",
        lambda: build_transitions(bad_frame, expected_frames=25650, expected_episodes=206, fps=10.0),
    ))
    bad_time = _mutate(columns, "timestamp")
    bad_time["timestamp"][1] = 0.25
    negative_cases.append(_expect_refusal(
        "discontinuous_timestamp",
        lambda: build_transitions(bad_time, expected_frames=25650, expected_episodes=206, fps=10.0),
    ))
    negative_cases.append(_expect_refusal(
        "episode_split_leakage",
        lambda: validate_split_episode_ids(
            {"train": [0, 1], "validation": [1], "test": [2]}, {0, 1, 2}
        ),
    ))
    gates["negative_cases"] = len(negative_cases) == 7 and all(
        case["status"] == "pass" for case in negative_cases
    )

    checkpoint = {
        "schema_version": "worldmodel-round19-checkpoint/1.0",
        "source": {
            "dataset_id": source.dataset_id,
            "revision": source.revision,
            "sha256": source.sha256,
            "license": source.license,
        },
        "split_episode_counts": adapter_report["split_episode_counts"],
        "model": conditioned_a.to_dict(),
        "model_sha256": conditioned_digest,
    }
    checkpoint_bytes = canonical_json(checkpoint)
    evidence = {
        "schema_version": "worldmodel-round19-evidence/1.0",
        "round": 19,
        "title": "Independent structured robotics data",
        "project_complete": False,
        "accepted_claim": "one pinned independent simulated structured dataset supports reasoning-only action-conditioned one-step environment prediction",
        "adapter": adapter_report,
        "metrics": metrics,
        "model_artifacts": {
            "action_conditioned_sha256": conditioned_digest,
            "action_ablated_sha256": ablated_digest,
            "checkpoint_sha256": hashlib.sha256(checkpoint_bytes).hexdigest(),
        },
        "gates": gates,
        "negative_cases": negative_cases,
        "passed": all(gates.values()),
        "limits": [
            "simulated data only",
            "source-native coordinates with no SI-unit claim",
            "one task and one embodiment",
            "one-step prediction only",
            "no closed-loop success claim",
            "no independent-user evidence",
            "no hardware or safety approval",
        ],
    }
    outputs = config["outputs"]
    evidence_path = (config_path.parent / outputs["evidence"]).resolve()
    checkpoint_path = (config_path.parent / outputs["checkpoint"]).resolve()
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.write_bytes(checkpoint_bytes)
    evidence_path.write_bytes(canonical_json(evidence))
    return evidence


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["passed"] else 1)
