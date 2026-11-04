from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
import torch.nn.functional as F

from src.round680_decision_head import canonical_id, sha256, tensor_tree_hash
from src.round688_residual_dynamics import (
    ResidualSuccessorModel,
    normalize_actor_quaternions,
    task_utility,
)
from src.round693_graph_dynamics import GraphResidualDynamics, quaternion_geodesic
from src.round695_physics_arbitrator import (
    PhysicsArbitrator,
    arbitration_features,
    fuse_successors,
)


def stats(value: np.ndarray):
    mean = value.astype(np.float64).mean(0)
    scale = value.astype(np.float64).std(0)
    scale[scale < 1e-8] = 1.0
    return mean, scale


def fold_inventory(source_round: np.ndarray, task_index: np.ndarray) -> np.ndarray:
    folds = []
    for index, (source, task) in enumerate(zip(source_round, task_index, strict=True)):
        digest = hashlib.sha256(f"{int(source)}:{int(task)}:{index}".encode()).digest()
        folds.append(int.from_bytes(digest[:8], "big") % 3)
    return np.asarray(folds, dtype=np.int64)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def prepare_arrays(arrays: dict[str, np.ndarray]):
    count = len(arrays["input_raw_features"])
    raw_sets = arrays["input_raw_features"].astype(np.float32)
    raw = raw_sets.reshape(-1, 477)
    state = raw[:, :124].reshape(-1, 4, 31)
    edge = raw[:, 124:196].reshape(-1, 12, 6)
    action = raw[:, 204:212]
    goal = raw[:, 212:218]
    goal_mask = raw[:, 218:224]
    task_one = raw[:, 224:227]
    frozen = arrays["frozen_successor_mean"].reshape(-1, 4, 31).astype(np.float32)
    truth = arrays["true_successor"].reshape(-1, 4, 31).astype(np.float32)
    residual = arrays["residual_target"].reshape(-1, 4, 31).astype(np.float32)
    masks = np.broadcast_to(arrays["node_feature_mask"][:, None], (count, 8, 4, 31)).reshape(-1, 4, 31).astype(np.float32)
    tasks = np.repeat(arrays["task_index"][:, None], 8, axis=1).reshape(-1).astype(np.int64)
    utilities = arrays["utility_target"].reshape(-1).astype(np.float32)
    weights = np.repeat(np.where(arrays["high_utility_range_mask"], 2.0, 1.0)[:, None], 8, axis=1).reshape(-1).astype(np.float32)
    state_folds = fold_inventory(arrays["source_round"], arrays["task_index"])
    folds = np.repeat(state_folds[:, None], 8, axis=1).reshape(-1)
    return {
        "count": count, "raw_sets": raw_sets, "raw": raw, "state": state, "edge": edge,
        "action": action, "goal": goal, "goal_mask": goal_mask, "task_one": task_one,
        "frozen": frozen, "truth": truth, "residual": residual, "masks": masks,
        "tasks": tasks, "utilities": utilities, "weights": weights, "state_folds": state_folds,
        "folds": folds,
    }


def residual_stats(residual: np.ndarray, mask: np.ndarray, train: np.ndarray):
    mean = np.zeros((4, 31), dtype=np.float64)
    scale = np.ones((4, 31), dtype=np.float64)
    for row in range(4):
        for column in range(31):
            if mask[0, row, column]:
                values = residual[train, row, column].astype(np.float64)
                mean[row, column] = values.mean()
                scale[row, column] = max(values.std(), 1e-6)
    return mean, scale


def train_fold_base(data, fold: int, device: torch.device, output: Path, root: Path):
    train = data["folds"] != fold
    held = data["folds"] == fold
    train_indices = np.flatnonzero(train)
    held_indices = np.flatnonzero(held)
    raw_mean, raw_scale = stats(data["raw"][train])
    state_mean, state_scale = stats(data["state"][train])
    edge_mean, edge_scale = stats(data["edge"][train])
    action_mean, action_scale = stats(data["action"][train])
    goal_mean, goal_scale = stats(data["goal"][train])
    residual_mean, residual_scale = residual_stats(data["residual"], data["masks"], train)
    utility_mean = np.asarray([data["utilities"][train & (data["tasks"] == task)].mean() for task in range(3)], dtype=np.float32)
    utility_scale = np.asarray([max(data["utilities"][train & (data["tasks"] == task)].std(), 1e-6) for task in range(3)], dtype=np.float32)
    tensors = {key: torch.from_numpy(value).to(device) for key, value in {
        "flat_x": ((data["raw"] - raw_mean) / raw_scale).astype(np.float32),
        "node": ((data["state"] - state_mean) / state_scale).astype(np.float32),
        "mask": data["masks"], "edge": ((data["edge"] - edge_mean) / edge_scale).astype(np.float32),
        "action": ((data["action"] - action_mean) / action_scale).astype(np.float32),
        "goal": ((data["goal"] - goal_mean) / goal_scale).astype(np.float32),
        "task_one": data["task_one"], "frozen": data["frozen"], "truth": data["truth"], "current": data["state"],
        "geometry": data["goal"], "tasks": data["tasks"], "utilities": data["utilities"],
        "weights": data["weights"],
        "target": ((data["residual"] - residual_mean) / residual_scale).astype(np.float32),
    }.items()}
    rm = torch.from_numpy(residual_mean.astype(np.float32)).to(device)
    rs = torch.from_numpy(residual_scale.astype(np.float32)).to(device)
    um = torch.from_numpy(utility_mean).to(device)
    us = torch.from_numpy(utility_scale).to(device)
    generator = torch.Generator(device="cpu").manual_seed(695100 + fold)
    base_records, predictions = [], {}
    for architecture in ("flat", "graph"):
        seed = 695100 + fold * 10 + (0 if architecture == "flat" else 1)
        seed_everything(seed)
        model = ResidualSuccessorModel().to(device) if architecture == "flat" else GraphResidualDynamics().to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
        trace, started = [], perf_counter()
        for step in range(1, 3001):
            choice = torch.from_numpy(train_indices[torch.randint(0, len(train_indices), (512,), generator=generator).numpy()]).to(device)
            if architecture == "flat":
                z = model(tensors["flat_x"][choice]).reshape(-1, 4, 31)
            else:
                z = model(tensors["node"][choice], tensors["mask"][choice], tensors["edge"][choice], tensors["action"][choice], tensors["goal"][choice], tensors["task_one"][choice])
            valid = tensors["mask"][choice].bool()
            state_loss = (F.huber_loss(z[valid], tensors["target"][choice][valid], reduction="none", delta=1).reshape(512, -1).mean(1) * tensors["weights"][choice]).mean() / tensors["weights"][choice].mean()
            corrected = normalize_actor_quaternions(tensors["frozen"][choice] + z * rs + rm)
            predicted_utility = task_utility(corrected, tensors["current"][choice], tensors["geometry"][choice], tensors["tasks"][choice].long())
            utility_loss = (F.huber_loss((predicted_utility - um[tensors["tasks"][choice].long()]) / us[tensors["tasks"][choice].long()], (tensors["utilities"][choice] - um[tensors["tasks"][choice].long()]) / us[tensors["tasks"][choice].long()], reduction="none", delta=1) * tensors["weights"][choice]).mean() / tensors["weights"][choice].mean()
            quaternion_loss = quaternion_geodesic(corrected, tensors["truth"][choice]) .mean() if architecture == "graph" else torch.zeros((), device=device)
            loss = state_loss + utility_loss + quaternion_loss
            optimizer.zero_grad(set_to_none=True); loss.backward()
            gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1).item()); optimizer.step()
            if step == 1 or step % 100 == 0 or step == 3000:
                trace.append({"step": step, "loss": float(loss.detach().cpu()), "state_huber": float(state_loss.detach().cpu()), "utility_huber": float(utility_loss.detach().cpu()), "quaternion_geodesic": float(quaternion_loss.detach().cpu()), "gradient_norm_before_clip": gradient})
        model.eval()
        held_tensor = torch.from_numpy(held_indices).to(device)
        chunks = []
        with torch.inference_mode():
            for indices in held_tensor.split(1024):
                if architecture == "flat":
                    z = model(tensors["flat_x"][indices]).reshape(-1, 4, 31)
                else:
                    z = model(tensors["node"][indices], tensors["mask"][indices], tensors["edge"][indices], tensors["action"][indices], tensors["goal"][indices], tensors["task_one"][indices])
                chunks.append(normalize_actor_quaternions(tensors["frozen"][indices] + z * rs + rm).cpu())
        successor = torch.cat(chunks).numpy().astype(np.float32)
        utility = task_utility(torch.from_numpy(successor), torch.from_numpy(data["state"][held]), torch.from_numpy(data["goal"][held]), torch.from_numpy(data["tasks"][held])).numpy().astype(np.float32)
        predictions[architecture] = (held_indices, successor, utility)
        checkpoint_path = output / f"fold-{fold}-{architecture}-terminal.pt"
        checkpoint = {"schema": "worldmodel.round695.out-of-fold-base-checkpoint.v1", "round": 695, "fold": fold, "architecture": architecture, "seed": seed, "optimizer_steps": 3000, "held_fold_excluded": True, "model_state_dict": model.state_dict(), "raw_mean": torch.from_numpy(raw_mean), "raw_scale": torch.from_numpy(raw_scale), "state_mean": torch.from_numpy(state_mean), "state_scale": torch.from_numpy(state_scale), "edge_mean": torch.from_numpy(edge_mean), "edge_scale": torch.from_numpy(edge_scale), "action_mean": torch.from_numpy(action_mean), "action_scale": torch.from_numpy(action_scale), "goal_mean": torch.from_numpy(goal_mean), "goal_scale": torch.from_numpy(goal_scale), "residual_mean": torch.from_numpy(residual_mean.astype(np.float32)), "residual_scale": torch.from_numpy(residual_scale.astype(np.float32))}
        torch.save(checkpoint, checkpoint_path)
        trace_path = output / f"fold-{fold}-{architecture}-trace.json"; trace_path.write_text(json.dumps(trace, indent=2) + "\n")
        base_records.append({"fold": fold, "architecture": architecture, "seed": seed, "training_candidate_count": int(train.sum()), "held_candidate_count": int(held.sum()), "optimizer_steps": 3000, "wall_time_seconds": perf_counter() - started, "checkpoint_path": str(checkpoint_path.relative_to(root)).replace("\\", "/"), "checkpoint_sha256": sha256(checkpoint_path), "parameter_hash": tensor_tree_hash(model.state_dict()), "trace_path": str(trace_path.relative_to(root)).replace("\\", "/"), "trace_sha256": sha256(trace_path), "terminal_metrics": trace[-1]})
    return base_records, predictions


def main() -> None:
    root = Path(__file__).resolve().parent
    target_dir = root / "data/round691-aggregated-dynamics-targets"
    output = root / "build-round695-physics-arbitration-training"; output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((target_dir / "manifest.json").read_text())
    verification = json.loads((target_dir / "verification.json").read_text())
    if verification.get("status") != "passed" or manifest.get("manifest_id") != "e888d582f6224aabffc6de863cef879a4fb922d00819205c12c33ce456d966c0":
        raise SystemExit("Round695 training corpus differs")
    with np.load(target_dir / "targets.npz", allow_pickle=False) as source:
        arrays = {key: source[key].copy() for key in source.files}
    data = prepare_arrays(arrays)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    flat_oof = np.empty_like(data["truth"]); graph_oof = np.empty_like(data["truth"])
    flat_utility_oof = np.empty_like(data["utilities"]); graph_utility_oof = np.empty_like(data["utilities"])
    base_records = []
    for fold in range(3):
        records, predictions = train_fold_base(data, fold, device, output, root); base_records.extend(records)
        for architecture, target_states, target_utilities in (("flat", flat_oof, flat_utility_oof), ("graph", graph_oof, graph_utility_oof)):
            indices, states, utilities = predictions[architecture]; target_states[indices] = states; target_utilities[indices] = utilities
    tensor = lambda value: torch.from_numpy(value).to(device)
    raw_features = arbitration_features(tensor(data["task_one"]), tensor(data["action"]), tensor(data["goal"]), tensor(data["goal_mask"]), tensor(flat_utility_oof), tensor(graph_utility_oof), tensor(data["state"]), tensor(data["masks"]), tensor(flat_oof), tensor(graph_oof)).cpu().numpy().astype(np.float32)
    feature_mean, feature_scale = stats(raw_features)
    normalized = ((raw_features - feature_mean) / feature_scale).astype(np.float32)
    oof_path = output / "out-of-fold-predictions.npz"
    np.savez_compressed(oof_path, fold=data["folds"], state_fold=data["state_folds"], flat_successor=flat_oof, graph_successor=graph_oof, flat_utility=flat_utility_oof, graph_utility=graph_utility_oof, arbitration_features=raw_features, normalized_features=normalized)
    X = tensor(normalized); FL = tensor(flat_oof); GR = tensor(graph_oof); TR = tensor(data["truth"]); CU = tensor(data["state"]); GE = tensor(data["goal"]); TA = tensor(data["tasks"]).long(); MA = tensor(data["masks"]).bool(); WT = tensor(data["weights"])
    utility_mean = tensor(np.asarray([data["utilities"][data["tasks"] == task].mean() for task in range(3)], dtype=np.float32)); utility_scale = tensor(np.asarray([max(data["utilities"][data["tasks"] == task].std(), 1e-6) for task in range(3)], dtype=np.float32)); UT = tensor(data["utilities"])
    arbitration_records = []
    for seed in (69501, 69502, 69503):
        seed_everything(seed); model = PhysicsArbitrator().to(device); optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); generator = torch.Generator(device="cpu").manual_seed(seed); trace = []; started = perf_counter()
        for step in range(1, 4001):
            choice = torch.randint(0, len(X), (512,), generator=generator).to(device); alpha = model(X[choice]); fused = normalize_actor_quaternions(fuse_successors(FL[choice], GR[choice], alpha)); valid = MA[choice]
            state_loss = (F.huber_loss(fused[valid], TR[choice][valid], reduction="none", delta=.01).reshape(512, -1).mean(1) * WT[choice]).mean() / WT[choice].mean()
            quaternion_loss = (quaternion_geodesic(fused, TR[choice]) * WT[choice]).mean() / WT[choice].mean(); predicted_utility = task_utility(fused, CU[choice], GE[choice], TA[choice]); utility_loss = (F.huber_loss((predicted_utility - utility_mean[TA[choice]]) / utility_scale[TA[choice]], (UT[choice] - utility_mean[TA[choice]]) / utility_scale[TA[choice]], reduction="none", delta=1) * WT[choice]).mean() / WT[choice].mean(); loss = state_loss + quaternion_loss + utility_loss
            optimizer.zero_grad(set_to_none=True); loss.backward(); gradient = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1).item()); optimizer.step()
            if step == 1 or step % 100 == 0 or step == 4000: trace.append({"step": step, "loss": float(loss.detach().cpu()), "state_huber": float(state_loss.detach().cpu()), "quaternion_geodesic": float(quaternion_loss.detach().cpu()), "utility_huber": float(utility_loss.detach().cpu()), "gradient_norm_before_clip": gradient})
        checkpoint_path = output / f"arbitrator-{seed}-terminal.pt"; checkpoint = {"schema": "worldmodel.round695.physics-arbitrator-checkpoint.v1", "round": 695, "seed": seed, "optimizer_steps": 4000, "feature_mean": torch.from_numpy(feature_mean), "feature_scale": torch.from_numpy(feature_scale), "model_state_dict": model.state_dict(), "round693_evaluation_access_count": 0, "round684_access_count": 0}; torch.save(checkpoint, checkpoint_path); trace_path = output / f"arbitrator-{seed}-trace.json"; trace_path.write_text(json.dumps(trace, indent=2) + "\n"); arbitration_records.append({"seed": seed, "optimizer_steps": 4000, "wall_time_seconds": perf_counter() - started, "checkpoint_path": str(checkpoint_path.relative_to(root)).replace("\\", "/"), "checkpoint_sha256": sha256(checkpoint_path), "parameter_hash": tensor_tree_hash(model.state_dict()), "trace_path": str(trace_path.relative_to(root)).replace("\\", "/"), "trace_sha256": sha256(trace_path), "terminal_metrics": trace[-1]})
    result = {"schema": "worldmodel.round695.physics-arbitration-training-result.v1", "round": 695, "status": "terminal_training_complete_evaluation_unopened", "training_manifest_id": manifest["manifest_id"], "training_verification_evidence_id": verification["evidence_id"], "preregistration_sha256": sha256(root / "specs/round695_physics_arbitration_preregistration.json"), "fold_assignment": "sha256(source_round:task_index:state_index)_mod_3", "state_fold_counts": {str(fold): int(np.sum(data["state_folds"] == fold)) for fold in range(3)}, "candidate_fold_counts": {str(fold): int(np.sum(data["folds"] == fold)) for fold in range(3)}, "base_runs": base_records, "arbitrator_runs": arbitration_records, "oof_prediction_sha256": sha256(oof_path), "oof_prediction_path": str(oof_path.relative_to(root)).replace("\\", "/"), "round693_evaluation_access_count": 0, "round684_access_count": 0, "round694_access_count": 0, "round695_evaluation_access_count": 0, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (output / "training-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps({"status": result["status"], "state_fold_counts": result["state_fold_counts"], "base_runs": base_records, "arbitrator_runs": arbitration_records, "result_id": result["result_id"]}, indent=2))


if __name__ == "__main__":
    main()
