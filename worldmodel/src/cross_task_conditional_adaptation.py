from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical

GATE7_EVIDENCE = "4bc1fc443f7f40d4a0bfd0dae4ef14503b59ee5be6a42d0054c0963977142414"
GATE7_RECEIPT = "b39ff57bc25a30a7df095e4b142ad6846208da29b3c6d6134d9789f8c5913ff6"
GATE5_RECEIPT = "ee8de41532af4b560836bd22b56a58eb886151dcc3ea4a261770aced65bb51b7"
GATE4_RECEIPT = "1e6115a2333570b39912c7659e25799d2168746e8467b67681df757beec85072"
GATE3_RECEIPT = "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa"
OBJECTIVE_SHA256 = "e3813f5c71c49dc4e49491729a7a77d385ef83df5a2b764e1d4aaa2f626cbebc"


class CrossTaskConditionalAdaptationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossTaskConditionalAdaptationError("adaptation JSON input differs") from error
    if not isinstance(value, dict):
        raise CrossTaskConditionalAdaptationError("adaptation JSON root differs")
    return value


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value); stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossTaskConditionalAdaptationError(label + " differs")


def _digest_rows(rows: list[tuple[int, int, list[float], list[float]]]) -> str:
    digest = hashlib.sha256()
    for episode, frame, first, second in rows:
        digest.update(struct.pack("<II", episode, frame)); values = first + second
        digest.update(struct.pack("<" + "f" * len(values), *values))
    return digest.hexdigest()


def _new_model(torch: Any, input_dimension: int) -> Any:
    return torch.nn.Sequential(torch.nn.Linear(input_dimension, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 14))


def _load_model(torch: Any, input_dimension: int, checkpoint: Path) -> Any:
    try:
        from safetensors.torch import load_file
    except ImportError as error:
        raise CrossTaskConditionalAdaptationError("safetensors is required") from error
    model = _new_model(torch, input_dimension); model.load_state_dict(load_file(str(checkpoint), device="cpu")); model.eval(); return model


def _predict(torch: Any, model: Any, state: np.ndarray, action: np.ndarray | None, input_mean: np.ndarray, input_std: np.ndarray, target_mean: np.ndarray, target_std: np.ndarray) -> np.ndarray:
    if action is None:
        features, mean, std = state, input_mean[:14], input_std[:14]
    else:
        features, mean, std = np.concatenate((state, action, action - state), axis=1), input_mean, input_std
    normalized = ((features.astype(np.float64) - mean) / std).astype(np.float32)
    with torch.inference_mode(): prediction = model(torch.from_numpy(normalized)).numpy()
    return prediction.astype(np.float64) * target_std + target_mean


def _metric(actual: np.ndarray, predicted: np.ndarray) -> dict[str, Any]:
    error = actual.astype(np.float64) - predicted.astype(np.float64); absolute = np.abs(error)
    squared_error_sum = float(np.sum(error * error, dtype=np.float64)); absolute_error_sum = float(np.sum(absolute, dtype=np.float64)); count = int(error.size)
    return {"rmse": math.sqrt(squared_error_sum / count), "mae": absolute_error_sum / count, "squared_error_sum": squared_error_sum, "absolute_error_sum": absolute_error_sum, "scalar_count": count}


def run_cross_task_conditional_adaptation(
    gate7_evidence_path: Path,
    zero_shot_certificate_path: Path,
    preregistration_certificate_path: Path,
    tensorization_certificate_path: Path,
    role_certificate_path: Path,
    package_root: Path,
    state_only_checkpoint_path: Path,
    round659_objective_path: Path,
    cache_root: Path,
    bundle_root: Path,
    output_checkpoint_path: Path,
) -> dict[str, Any]:
    gate7 = _load(gate7_evidence_path); _verify(gate7, "evidence_identity", GATE7_EVIDENCE, "worldmodel.round660.cross-task-zero-shot-evaluation-evidence.v1", "Gate 7 evidence")
    zero_shot = _load(zero_shot_certificate_path); _verify(zero_shot, "zero_shot_evaluation_receipt_id", GATE7_RECEIPT, "worldmodel.round660.cross-task-zero-shot-evaluation-certificate.v1", "zero-shot certificate")
    prereg = _load(preregistration_certificate_path); _verify(prereg, "evaluation_preregistration_receipt_id", GATE5_RECEIPT, "worldmodel.round660.cross-task-evaluation-preregistration-certificate.v1", "preregistration certificate")
    tensors = _load(tensorization_certificate_path); _verify(tensors, "cross_task_tensorization_receipt_id", GATE4_RECEIPT, "worldmodel.round660.cross-task-tensorization-certificate.v1", "tensorization certificate")
    roles = _load(role_certificate_path); _verify(roles, "cross_task_role_commitment_receipt_id", GATE3_RECEIPT, "worldmodel.round660.cross-task-role-commitment-certificate.v1", "role certificate")
    if not (gate7.get("zero_shot_evaluation_receipt_id") == zero_shot["zero_shot_evaluation_receipt_id"] and zero_shot.get("evaluation_preregistration_receipt_id") == prereg["evaluation_preregistration_receipt_id"] and prereg.get("cross_task_tensorization_receipt_id") == tensors["cross_task_tensorization_receipt_id"] and tensors.get("cross_task_role_commitment_receipt_id") == roles["cross_task_role_commitment_receipt_id"]):
        raise CrossTaskConditionalAdaptationError("adaptation lineage differs")
    if not (zero_shot.get("zero_shot_accepted") is False and zero_shot.get("adaptation_required") is True and zero_shot.get("negative_transfer_detected") is True):
        raise CrossTaskConditionalAdaptationError("adaptation trigger is not active")
    adaptation_policy = prereg["conditional_adaptation"]; optimizer_policy = adaptation_policy["optimizer"]
    if not (adaptation_policy["trigger"] == "if_and_only_if_zero_shot_acceptance_is_false" and adaptation_policy["only_training_role"] == "adaptation_train" and optimizer_policy == {"name": "adamw", "learning_rate": 0.0001, "weight_decay": 0.000001, "batch_size": 256, "epochs": 20, "gradient_norm_clip": 1.0, "loss": "mean_squared_error_normalized_residual", "seed": 66001} and prereg["adaptation_optimizer_steps_maximum"] == 380):
        raise CrossTaskConditionalAdaptationError("frozen adaptation policy differs")
    model_path = package_root / "model.safetensors"; manifest = _load(package_root / "manifest.json")
    if not (manifest.get("package_receipt_id") == prereg["frozen_zero_shot_package_receipt_id"] and hashlib.sha256(model_path.read_bytes()).hexdigest() == prereg["frozen_conditioned_checkpoint_sha256"] and hashlib.sha256(state_only_checkpoint_path.read_bytes()).hexdigest() == prereg["frozen_state_only_checkpoint_sha256"] and hashlib.sha256(round659_objective_path.read_bytes()).hexdigest() == OBJECTIVE_SHA256):
        raise CrossTaskConditionalAdaptationError("frozen model or baseline differs")
    for name, row in manifest.get("artifacts", {}).items():
        path = package_root / name
        if not path.is_file() or path.stat().st_size != row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]: raise CrossTaskConditionalAdaptationError("frozen package artifact differs")
    normalization = _load(package_root / "normalization.json")["normalization"]
    input_mean = np.asarray(normalization["input"]["mean"], dtype=np.float64); input_std = np.asarray(normalization["input"]["std"], dtype=np.float64)
    target_mean = np.asarray(normalization["target"]["mean"], dtype=np.float64); target_std = np.asarray(normalization["target"]["std"], dtype=np.float64)
    objective = _load(round659_objective_path); gains = np.asarray(objective["baseline_certificate"]["train_only_per_coordinate_servo_gains"], dtype=np.float64)
    if input_mean.shape != (42,) or input_std.shape != (42,) or target_mean.shape != (14,) or target_std.shape != (14,) or gains.shape != (14,) or not np.all(input_std > 0) or not np.all(target_std > 0): raise CrossTaskConditionalAdaptationError("frozen normalization or servo differs")
    adaptation_rows = {row["file"]: row for row in tensors["artifact_certificates"]["adaptation_train"]}; adapted_rows = {row["file"]: row for row in tensors["artifact_certificates"]["adapted_test"]}
    if set(adaptation_rows) != {"adaptation_train-input.npy", "adaptation_train-target.npy", "adaptation_train-metadata.npy"} or set(adapted_rows) != {"adapted_test-input.npy", "adapted_test-metadata.npy"}: raise CrossTaskConditionalAdaptationError("adaptation role artifact set differs")
    for row in [*adaptation_rows.values(), *adapted_rows.values()]:
        path = bundle_root / row["file"]
        if not path.is_file() or path.stat().st_size != row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]: raise CrossTaskConditionalAdaptationError("adaptation tensor artifact differs")
    if (bundle_root / "adapted_test-target.npy").exists(): raise CrossTaskConditionalAdaptationError("raw adapted-test target exists")
    train_x = np.load(bundle_root / "adaptation_train-input.npy", allow_pickle=False); train_y = np.load(bundle_root / "adaptation_train-target.npy", allow_pickle=False); train_metadata = np.load(bundle_root / "adaptation_train-metadata.npy", allow_pickle=False)
    if train_x.shape != (4788, 42) or train_y.shape != (4788, 14) or train_metadata.shape != (4788, 2) or not np.isfinite(train_x).all() or not np.isfinite(train_y).all(): raise CrossTaskConditionalAdaptationError("adaptation tensor differs")
    expected_train_ids = roles["role_certificates"]["adaptation_train"]["episode_ids"]
    if not np.array_equal(train_metadata, np.asarray([(episode, frame) for episode in expected_train_ids for frame in range(399)], dtype=np.int32)): raise CrossTaskConditionalAdaptationError("adaptation metadata differs")
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        import torch
        from safetensors.torch import load_file, save_file
    except ImportError as error: raise CrossTaskConditionalAdaptationError("PyArrow, PyTorch, and safetensors are required") from error
    torch.set_num_threads(1); torch.manual_seed(optimizer_policy["seed"]); torch.use_deterministic_algorithms(True)
    model = _new_model(torch, 42); model.load_state_dict(load_file(str(model_path), device="cpu")); model.train()
    normalized_x = torch.from_numpy(((train_x.astype(np.float64) - input_mean) / input_std).astype(np.float32)); normalized_y = torch.from_numpy(((train_y.astype(np.float64) - target_mean) / target_std).astype(np.float32))
    optimizer = torch.optim.AdamW(model.parameters(), lr=optimizer_policy["learning_rate"], weight_decay=optimizer_policy["weight_decay"])
    generator = torch.Generator(device="cpu"); generator.manual_seed(optimizer_policy["seed"])
    epoch_losses: list[float] = []; optimizer_steps = 0
    initial_model = _load_model(torch, 42, model_path); initial_prediction = _predict(torch, initial_model, train_x[:, :14], train_x[:, 14:28], input_mean, input_std, target_mean, target_std); initial_train_rmse = _metric(train_y.astype(np.float64), initial_prediction)["rmse"]
    for _epoch in range(optimizer_policy["epochs"]):
        permutation = torch.randperm(len(normalized_x), generator=generator); loss_sum = 0.0; sample_count = 0
        for start in range(0, len(normalized_x), optimizer_policy["batch_size"]):
            indices = permutation[start:start + optimizer_policy["batch_size"]]; bx, by = normalized_x[indices], normalized_y[indices]
            optimizer.zero_grad(set_to_none=True); prediction = model(bx); loss = torch.mean((prediction - by) ** 2); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), optimizer_policy["gradient_norm_clip"]); optimizer.step()
            loss_sum += float(loss.detach()) * len(indices); sample_count += len(indices); optimizer_steps += 1
        epoch_losses.append(loss_sum / sample_count)
    if optimizer_steps != 380: raise CrossTaskConditionalAdaptationError("adaptation optimizer step count differs")
    model.eval(); output_checkpoint_path.parent.mkdir(parents=True, exist_ok=True); save_file(model.state_dict(), str(output_checkpoint_path))
    adapted_checkpoint_sha256 = hashlib.sha256(output_checkpoint_path.read_bytes()).hexdigest(); adapted_checkpoint_bytes = output_checkpoint_path.stat().st_size
    final_train_prediction = _predict(torch, model, train_x[:, :14], train_x[:, 14:28], input_mean, input_std, target_mean, target_std); final_train_rmse = _metric(train_y.astype(np.float64), final_train_prediction)["rmse"]
    test_input = np.load(bundle_root / "adapted_test-input.npy", allow_pickle=False); test_metadata = np.load(bundle_root / "adapted_test-metadata.npy", allow_pickle=False)
    if test_input.shape != (3192, 42) or test_metadata.shape != (3192, 2): raise CrossTaskConditionalAdaptationError("adapted-test input differs")
    shard_paths = [cache_root / f"data/chunk-000/file-{index:03d}.parquet" for index in range(3)]; expected_hashes = ["ca1ac794a57aedc45665c7406938790af55371f128dac91a5e2f117b082cc56e", "0515a20b6eb63ab586be69db89e049b3650a987872baa654f59ef72545fa2d6c", "351c78b99a4829ce3718aaf6ee91988f59c901071ed785ab0920cb597deb899f"]
    if any(hashlib.sha256(path.read_bytes()).hexdigest() != expected for path, expected in zip(shard_paths, expected_hashes)): raise CrossTaskConditionalAdaptationError("publisher data differs")
    table = pa.concat_tables([pq.read_table(path, columns=["observation.state", "action", "episode_index", "frame_index"]) for path in shard_paths]); states = table["observation.state"].to_pylist(); actions = table["action"].to_pylist(); episodes = table["episode_index"].to_pylist(); frames = table["frame_index"].to_pylist()
    test_ids = roles["role_certificates"]["adapted_test"]["episode_ids"]; input_rows = []; target_rows = []; episode_states = {}; episode_actions = {}
    for episode in test_ids:
        base = episode * 400; state_rows = np.asarray(states[base:base + 400], dtype=np.float64); action_rows = np.asarray(actions[base:base + 400], dtype=np.float64); episode_states[episode], episode_actions[episode] = state_rows, action_rows
        for frame in range(399):
            row = base + frame
            if episodes[row] != episode or frames[row] != frame: raise CrossTaskConditionalAdaptationError("adapted-test ordering differs")
            input_rows.append((episode, frame, [float(value) for value in states[row]], [float(value) for value in actions[row]])); target_rows.append((episode, frame, [float(value) for value in states[row + 1]], []))
    input_commitment, target_commitment = _digest_rows(input_rows), _digest_rows(target_rows); committed = roles["role_certificates"]["adapted_test"]
    if input_commitment != committed["input_commitment_sha256"] or target_commitment != committed["target_commitment_sha256"]: raise CrossTaskConditionalAdaptationError("opened adapted-test commitment differs")
    if not np.array_equal(test_metadata, np.asarray([(episode, frame) for episode in test_ids for frame in range(399)], dtype=np.int32)): raise CrossTaskConditionalAdaptationError("adapted-test metadata differs")
    state = test_input[:, :14].astype(np.float64); action = test_input[:, 14:28].astype(np.float64); target_next_state = np.asarray([row[2] for row in target_rows], dtype=np.float64); target_residual = target_next_state - state
    state_only_model = _load_model(torch, 14, state_only_checkpoint_path)
    predictions = {"adapted": _predict(torch, model, state, action, input_mean, input_std, target_mean, target_std), "frozen_zero_shot": _predict(torch, initial_model, state, action, input_mean, input_std, target_mean, target_std), "persistence": np.zeros_like(target_residual), "direct_command": action - state, "servo": (action - state) * gains, "state_only": _predict(torch, state_only_model, state, None, input_mean, input_std, target_mean, target_std)}
    one_step = {name: _metric(target_residual, prediction) for name, prediction in predictions.items()}; per_episode = {}; subgroups = {subgroup: {name: _metric(target_residual[:, indices], prediction[:, indices]) for name, prediction in predictions.items()} for subgroup, indices in prereg["subgroups"].items()}
    for index, episode in enumerate(test_ids):
        rows = slice(index * 399, (index + 1) * 399); per_episode[str(episode)] = {name: {"rmse": _metric(target_residual[rows], prediction[rows])["rmse"], "mae": _metric(target_residual[rows], prediction[rows])["mae"]} for name, prediction in predictions.items()}
    rollout = {}
    for horizon in prereg["rollout_horizons"]:
        accumulated = {name: {"squared_error_sum": 0.0, "absolute_error_sum": 0.0, "scalar_count": 0} for name in predictions}
        for episode in test_ids:
            source_states, source_actions = episode_states[episode], episode_actions[episode]; starts = np.arange(0, 400 - horizon); actual = source_states[starts + horizon]; initial = source_states[starts]
            current_adapted = initial.copy(); current_frozen = initial.copy(); current_servo = initial.copy(); current_direct = initial.copy(); current_state_only = initial.copy()
            for step in range(horizon):
                recorded_action = source_actions[starts + step]; current_adapted += _predict(torch, model, current_adapted, recorded_action, input_mean, input_std, target_mean, target_std); current_frozen += _predict(torch, initial_model, current_frozen, recorded_action, input_mean, input_std, target_mean, target_std); current_servo += (recorded_action - current_servo) * gains; current_direct = recorded_action.copy(); current_state_only += _predict(torch, state_only_model, current_state_only, None, input_mean, input_std, target_mean, target_std)
            terminal = {"adapted": current_adapted, "frozen_zero_shot": current_frozen, "persistence": initial, "direct_command": current_direct, "servo": current_servo, "state_only": current_state_only}
            for name, prediction in terminal.items():
                metric = _metric(actual, prediction)
                for key in ("squared_error_sum", "absolute_error_sum", "scalar_count"): accumulated[name][key] += metric[key]
        rollout[str(horizon)] = {name: {**values, "rmse": math.sqrt(values["squared_error_sum"] / values["scalar_count"]), "mae": values["absolute_error_sum"] / values["scalar_count"]} for name, values in accumulated.items()}
    acceptance_policy = adaptation_policy["adapted_test_acceptance"]; adapted_rmse = one_step["adapted"]["rmse"]
    acceptance = {"frozen_zero_shot": adapted_rmse <= acceptance_policy["adapted_maximum_rmse_fraction_of_frozen_zero_shot"] * one_step["frozen_zero_shot"]["rmse"], "persistence": adapted_rmse <= acceptance_policy["adapted_maximum_rmse_fraction_of_persistence"] * one_step["persistence"]["rmse"], "horizon10_frozen_zero_shot": rollout["10"]["adapted"]["rmse"] <= acceptance_policy["adapted_horizon10_maximum_rmse_fraction_of_frozen_zero_shot"] * rollout["10"]["frozen_zero_shot"]["rmse"]}
    adapted_test_accepted = all(acceptance.values())
    result = {"schema": "worldmodel.round660.conditional-adaptation-evaluation-certificate.v1", "status": "adaptation_accepted" if adapted_test_accepted else "adaptation_rejected_no_retry", "gate7_evidence_identity": gate7["evidence_identity"], "zero_shot_evaluation_receipt_id": zero_shot["zero_shot_evaluation_receipt_id"], "evaluation_preregistration_receipt_id": prereg["evaluation_preregistration_receipt_id"], "cross_task_tensorization_receipt_id": tensors["cross_task_tensorization_receipt_id"], "cross_task_role_commitment_receipt_id": roles["cross_task_role_commitment_receipt_id"], "adaptation_trigger_satisfied": True, "adaptation_episode_ids": expected_train_ids, "adaptation_episode_count": 12, "adaptation_transition_count": 4788, "adaptation_seed": 66001, "adaptation_epochs": 20, "adaptation_optimizer_steps": optimizer_steps, "adaptation_model_count": 1, "initial_checkpoint_sha256": prereg["frozen_conditioned_checkpoint_sha256"], "adapted_checkpoint_sha256": adapted_checkpoint_sha256, "adapted_checkpoint_bytes": adapted_checkpoint_bytes, "normalization_refit": False, "architecture_changed": False, "initial_adaptation_train_rmse": initial_train_rmse, "final_adaptation_train_rmse": final_train_rmse, "epoch_losses": epoch_losses, "adapted_test_episode_ids": test_ids, "adapted_test_episode_count": 8, "adapted_test_transition_count": 3192, "adapted_test_open_count": 1, "deterministic_replay_is_not_an_additional_scientific_open": True, "opened_adapted_test_input_commitment_sha256": input_commitment, "opened_adapted_test_target_commitment_sha256": target_commitment, "one_step_metrics": one_step, "one_step_subgroup_metrics": subgroups, "one_step_per_episode_metrics": per_episode, "rollout_terminal_metrics": rollout, "adapted_test_acceptance": acceptance, "adapted_test_accepted": adapted_test_accepted, "retry_performed": False, "raw_adapted_test_target_artifact_emitted": False, "retuning_after_open_performed": False, "zero_shot_test_reopened": False, "adapted_test_targets_opened": True, "training_executed": True, "inference_executed": True, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["conditional_adaptation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest(); return result


__all__ = ["CrossTaskConditionalAdaptationError", "run_cross_task_conditional_adaptation"]
