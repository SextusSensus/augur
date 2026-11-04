"""One-open protected whole-task evaluation for Round 671 ALOHA insertion."""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np

from .multitask_development_tensorization import _descriptor_arrays
from .multitask_within_domain_evaluation import Predictor, _metric
from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from .variable_scene_reasoning_contract import canonical


class MultitaskWholeTaskEvaluationError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _receipt(row: dict, key: str) -> bool:
    unsigned = dict(row)
    stored = unsigned.pop(key, None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def _digest(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, first, second in rows:
        digest.update(struct.pack("<II", episode, frame))
        values = first + second
        digest.update(struct.pack("<" + "f" * len(values), *values))
    return digest.hexdigest()


def _load_models(models_root: Path):
    from safetensors.torch import load_file

    training = json.loads((models_root / "training-certificate.json").read_text())
    rows = {row["model_id"]: row for row in training["models"]}
    mapping = {
        "primary0": "primary-671501",
        "primary1": "primary-671502",
        "primary2": "primary-671503",
        "state_only": "shared-state-only-671511",
    }
    models = {}
    for name, model_id in mapping.items():
        row = rows[model_id]
        checkpoint = models_root / row["checkpoint"]
        if _sha(checkpoint) != row["checkpoint_sha256"]:
            raise MultitaskWholeTaskEvaluationError("checkpoint custody differs")
        model = build_typed_token_dynamics_v2(state_only=row["state_only"])
        model.load_state_dict(load_file(str(checkpoint)))
        model.eval()
        models[name] = model
    return models


def execute(
    root: Path,
    predecessor_evidence_path: Path,
    policy_path: Path,
    representation_path: Path,
    bundle: Path,
    models_root: Path,
    output: Path,
) -> dict:
    if output.exists():
        raise MultitaskWholeTaskEvaluationError("whole-task role already opened")
    predecessor = json.loads(predecessor_evidence_path.read_text())
    policy = json.loads(policy_path.read_text())
    representation = json.loads(representation_path.read_text())
    if (
        not _receipt(predecessor, "evidence_identity")
        or predecessor.get("evidence_identity")
        != policy.get("predecessor_within_domain_evidence_identity")
        or predecessor.get("evaluation_verdict") != policy.get("predecessor_verdict")
    ):
        raise MultitaskWholeTaskEvaluationError("within-domain predecessor differs")
    role_path = root / policy["role_commitment"]
    source_role_path = root / policy["source_role_certificate"]
    if (
        _sha(role_path) != policy["role_commitment_sha256"]
        or _sha(source_role_path) != policy["source_role_certificate_sha256"]
    ):
        raise MultitaskWholeTaskEvaluationError("role custody differs")
    campaign_roles = json.loads(role_path.read_text())
    source_roles = json.loads(source_role_path.read_text())
    committed_parts = campaign_roles["roles"][policy["role"]]
    if (
        campaign_roles["role_summaries"][policy["role"]]["episode_count"]
        != policy["episode_count"]
        or campaign_roles["role_summaries"][policy["role"]]["transition_count"]
        != policy["example_count"]
        or {row["source_id"] for row in committed_parts} != {policy["task_id"]}
    ):
        raise MultitaskWholeTaskEvaluationError("whole-task population differs")
    for shard in policy["source_shards"]:
        if _sha(root / shard["path"]) != shard["sha256"]:
            raise MultitaskWholeTaskEvaluationError("insertion source differs")

    import pyarrow as pa
    import pyarrow.parquet as pq

    tables = [
        pq.read_table(
            root / shard["path"],
            columns=["observation.state", "action", "episode_index", "frame_index"],
        )
        for shard in policy["source_shards"]
    ]
    table = pa.concat_tables(tables)
    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    episode_column = table["episode_index"].to_pylist()
    frame_column = table["frame_index"].to_pylist()
    if len(states) != 20_000:
        raise MultitaskWholeTaskEvaluationError("insertion frame count differs")

    inputs: list[np.ndarray] = []
    targets: list[np.ndarray] = []
    metadata: list[list[int]] = []
    episodes: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    partition_by_episode: dict[int, str] = {}
    for part in policy["partitions"]:
        certificate = source_roles["role_certificates"][part["source_role"]]
        if (
            certificate["episode_count"] != part["episode_count"]
            or certificate["transition_count"] != part["example_count"]
            or certificate["input_commitment_sha256"] != part["input_commitment"]
            or certificate["target_commitment_sha256"] != part["target_commitment"]
        ):
            raise MultitaskWholeTaskEvaluationError("source partition commitment differs")
        input_rows = []
        target_rows = []
        for episode in certificate["episode_ids"]:
            partition_by_episode[episode] = part["source_role"]
            base = episode * 400
            state_episode = np.asarray(states[base : base + 400], dtype=np.float64)
            action_episode = np.asarray(actions[base : base + 400], dtype=np.float64)
            episodes[episode] = (state_episode, action_episode)
            for frame in range(399):
                row = base + frame
                if (
                    int(episode_column[row]) != episode
                    or int(frame_column[row]) != frame
                    or int(episode_column[row + 1]) != episode
                    or int(frame_column[row + 1]) != frame + 1
                ):
                    raise MultitaskWholeTaskEvaluationError("transition ordering differs")
                state = [float(x) for x in states[row]]
                action = [float(x) for x in actions[row]]
                target_state = [float(x) for x in states[row + 1]]
                if not all(math.isfinite(x) for x in state + action + target_state):
                    raise MultitaskWholeTaskEvaluationError("nonfinite protected source")
                input_rows.append((episode, frame, state, action))
                target_rows.append((episode, frame, target_state, []))
                inputs.append(np.asarray(state + action, dtype=np.float32))
                targets.append(np.asarray(target_state, dtype=np.float32) - state_episode[frame].astype(np.float32))
                metadata.append([episode, frame])
        if _digest(input_rows) != part["input_commitment"] or _digest(target_rows) != part["target_commitment"]:
            raise MultitaskWholeTaskEvaluationError("opened partition commitment differs")

    values = np.asarray(inputs, dtype=np.float32)
    target = np.asarray(targets, dtype=np.float32)
    meta = np.asarray(metadata, dtype=np.int32)
    if len(values) != policy["example_count"] or len(episodes) != policy["episode_count"]:
        raise MultitaskWholeTaskEvaluationError("opened whole-task population differs")

    models = _load_models(models_root)
    predictor = Predictor(bundle, "aloha-transfer-cube", models, {})
    insertion_codes, insertion_valid, insertion_actions = _descriptor_arrays(
        representation, policy["task_id"], policy["adapter_id"]
    )
    predictor.codes = predictor.torch.from_numpy(insertion_codes.astype(np.float32))
    predictor.valid = predictor.torch.from_numpy(insertion_valid)
    predictor.actions = predictor.torch.from_numpy(insertion_actions)
    state = values[:, :14]
    action = values[:, 14:28]
    raw_primary = predictor.raw(["primary0", "primary1", "primary2"], state, action)
    predictions = {
        "shared_ensemble": predictor.tm
        + np.tanh(raw_primary).mean(axis=0) * predictor.ts,
        "shared_state_only": predictor.residual("state_only", state, action)[0],
        "persistence": np.zeros_like(target),
    }
    permuted = action.copy()
    for episode in sorted(episodes):
        rows = np.flatnonzero(meta[:, 0] == episode)
        permuted[rows] = np.roll(action[rows], policy["action_permutation_shift"], axis=0)
    predictions["action_permuted_primary"] = predictor.residual(
        "primary", state, permuted
    )[0]
    metrics = {
        name: _metric(target, prediction, predictor.cont, predictor.ts)
        for name, prediction in predictions.items()
    }
    partition_metrics = {}
    for part in policy["partitions"]:
        mask = np.asarray(
            [partition_by_episode[int(episode)] == part["source_role"] for episode in meta[:, 0]],
            dtype=bool,
        )
        partition_metrics[part["source_role"]] = {
            "episode_count": part["episode_count"],
            "example_count": int(mask.sum()),
            "metrics": {
                name: _metric(target[mask], prediction[mask], predictor.cont, predictor.ts)
                for name, prediction in predictions.items()
            },
        }
    episode_scores = []
    ensemble_error = (
        predictions["shared_ensemble"][:, predictor.cont] - target[:, predictor.cont]
    ) / predictor.ts[predictor.cont]
    for episode in sorted(episodes):
        rows = meta[:, 0] == episode
        episode_scores.append(float(np.max(np.abs(ensemble_error[rows]))))
    rollouts = {}
    for horizon in policy["rollout_horizons"]:
        horizon_metrics = {}
        for kind, label in (
            ("primary", "shared_ensemble"),
            ("state_only", "shared_state_only"),
            ("persistence", "persistence"),
        ):
            predicted = []
            truth = []
            for state_episode, action_episode in episodes.values():
                starts = np.arange(0, len(state_episode) - horizon)
                current = state_episode[starts].copy()
                for step in range(horizon):
                    current = predictor.step(kind, current, action_episode[starts + step])
                predicted.append(current)
                truth.append(state_episode[starts + horizon])
            predicted_array = np.concatenate(predicted)
            truth_array = np.concatenate(truth)
            horizon_metrics[label] = _metric(
                truth_array,
                predicted_array,
                np.ones(14, dtype=bool),
                predictor.ts,
            )
        rollouts[str(horizon)] = horizon_metrics
    shared_rmse = metrics["shared_ensemble"]["normalized_rmse"]
    criteria = {
        "beats_persistence": shared_rmse
        <= policy["acceptance"]["shared_rmse_fraction_of_persistence_max"]
        * metrics["persistence"]["normalized_rmse"],
        "action_permutation_increases_error": metrics["action_permuted_primary"][
            "normalized_rmse"
        ]
        >= (1 + policy["acceptance"]["action_permutation_rmse_increase_min"])
        * shared_rmse,
    }
    accepted = all(criteria.values())
    result = {
        "schema": "worldmodel.round671.whole-task-protected-evaluation.v1",
        "round": 671,
        "gate": 8,
        "stage": "whole_task_holdout",
        "status": "accepted" if accepted else "rejected_preserved",
        "predecessor_within_domain_evidence_identity": predecessor["evidence_identity"],
        "predecessor_verdict": predecessor["evaluation_verdict"],
        "role": policy["role"],
        "role_open_count": 1,
        "task_id": policy["task_id"],
        "body_id": policy["body_id"],
        "episode_count": len(episodes),
        "example_count": len(values),
        "partition_metrics": partition_metrics,
        "metrics": metrics,
        "rollouts": rollouts,
        "criteria": criteria,
        "accepted": accepted,
        "episode_score_sha256": hashlib.sha256(
            np.asarray(episode_scores, dtype="<f8").tobytes()
        ).hexdigest(),
        "formal_conformal_coverage_claim": False,
        "normalization_refit": False,
        "historical_insertion_model_used": False,
        "training_executed": False,
        "retry_count": 0,
        "retuning_performed": False,
        "raw_target_artifact_emitted": False,
        "whole_embodiment_holdout_opened": False,
        "stress_opened": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["whole_task_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    output.write_bytes(canonical(result))
    return result


__all__ = ["MultitaskWholeTaskEvaluationError", "execute"]
