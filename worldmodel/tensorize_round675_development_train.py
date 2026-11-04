from __future__ import annotations

import hashlib
import json
from pathlib import Path

import h5py
import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_train_tensorization.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
AUDIT_PATH = ROOT / "build-round675-source" / "round675-hdf5-train-only-audit.json"
OUT_DIR = ROOT / "data" / "round675-development-train"
TENSOR_PATH = OUT_DIR / "structured-transitions.npz"
MANIFEST_PATH = OUT_DIR / "tensorization-manifest.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_hash(array: np.ndarray) -> str:
    x = np.ascontiguousarray(array)
    header = json.dumps({"dtype": x.dtype.str, "shape": list(x.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + x.tobytes()).hexdigest()


def edge_features(states: np.ndarray, edge_index: np.ndarray) -> np.ndarray:
    result = np.empty((states.shape[0], edge_index.shape[1], 6), dtype=np.float32)
    for edge, (source, target) in enumerate(edge_index.T):
        result[:, edge, :3] = states[:, source, :3] - states[:, target, :3]
        result[:, edge, 3:] = states[:, source, 7:10] - states[:, target, 7:10]
    return result


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("Round 675 development tensorization is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    if not audit["passed"] or audit["evidence_id"] != spec["native_audit_evidence_id"]:
        raise ValueError("native audit evidence mismatch")

    edge_pairs = [(source, target) for source in range(4) for target in range(4) if source != target]
    edge_index = np.asarray(edge_pairs, dtype=np.int32).T
    mask = np.zeros((4, 31), dtype=np.bool_)
    mask[0, :] = True
    mask[1:, :13] = True
    states = []
    next_states = []
    actions = []
    task_indices = []
    episode_ids = []
    step_indices = []
    terminated = []
    truncated = []
    episode_offsets = [0]
    opened_keys = []

    for env_id in sorted(spec["task_index"], key=spec["task_index"].get):
        mapping = spec["task_node_mapping"][env_id]
        h5_path = ROOT / family["task_files"][env_id]["h5"]
        train_rows = roles["assignments"][env_id]["development_train"]
        with h5py.File(h5_path, "r") as source:
            for row in train_rows:
                episode_id = row["episode_id"]
                key = f"traj_{episode_id}"
                opened_keys.append(f"{env_id}/{key}")
                group = source[key]
                action = group["actions"][...]
                if action.dtype != np.float32 or action.ndim != 2 or action.shape[1] != 8:
                    raise ValueError(f"invalid action schema: {env_id}/{key}")
                count = action.shape[0]
                state = np.zeros((count + 1, 4, 31), dtype=np.float32)
                for node_index, node_name in enumerate(spec["node_order"]):
                    native = group["env_states"][mapping[node_name]][...]
                    width = 31 if node_index == 0 else 13
                    if native.dtype != np.float32 or native.shape != (count + 1, width):
                        raise ValueError(f"invalid node schema: {env_id}/{key}/{node_name}")
                    state[:, node_index, :width] = native
                term = group["terminated"][...]
                trunc = group["truncated"][...]
                if term.dtype != np.bool_ or trunc.dtype != np.bool_ or term.shape != (count,) or trunc.shape != (count,):
                    raise ValueError(f"invalid flag schema: {env_id}/{key}")
                states.append(state[:-1])
                next_states.append(state[1:])
                actions.append(action)
                task_indices.append(np.full(count, spec["task_index"][env_id], dtype=np.int32))
                episode_ids.append(np.full(count, int(episode_id), dtype=np.int32))
                step_indices.append(np.arange(count, dtype=np.int32))
                terminated.append(term)
                truncated.append(trunc)
                episode_offsets.append(episode_offsets[-1] + count)

    arrays = {
        "state": np.concatenate(states),
        "next_state": np.concatenate(next_states),
        "node_feature_mask": mask,
        "edge_index": edge_index,
        "action": np.concatenate(actions),
        "task_index": np.concatenate(task_indices),
        "episode_id": np.concatenate(episode_ids),
        "step_index": np.concatenate(step_indices),
        "terminated": np.concatenate(terminated),
        "truncated": np.concatenate(truncated),
        "episode_offsets": np.asarray(episode_offsets, dtype=np.int32),
    }
    arrays["edge_features"] = edge_features(arrays["state"], edge_index)
    arrays["next_edge_features"] = edge_features(arrays["next_state"], edge_index)
    for name, expected_shape in spec["output_arrays"].items():
        if list(arrays[name].shape) != expected_shape:
            raise ValueError(f"shape mismatch for {name}: {arrays[name].shape} != {expected_shape}")
    if not all(np.isfinite(value).all() for value in arrays.values() if np.issubdtype(value.dtype, np.floating)):
        raise ValueError("non-finite tensor")
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(TENSOR_PATH, **arrays)
    manifest = {
        "schema_version": 1,
        "round": 675,
        "role": "development_train",
        "source_native_audit_evidence_id": audit["evidence_id"],
        "role_commitment_id": roles["role_commitment_id"],
        "opened_group_count": len(opened_keys),
        "opened_group_keys_sha256": canonical(sorted(opened_keys)),
        "protected_group_open_count": 0,
        "arrays": {name: {"shape": list(value.shape), "dtype": value.dtype.str, "commitment": array_hash(value)} for name, value in arrays.items()},
        "npz_sha256": hashlib.sha256(TENSOR_PATH.read_bytes()).hexdigest(),
        "normalization_applied": False,
        "training_started": False,
        "visual_or_outcome_fields_used": False,
    }
    manifest["tensorization_id"] = canonical(manifest)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"tensorization_id": manifest["tensorization_id"], "npz_sha256": manifest["npz_sha256"], "transitions": arrays["state"].shape[0], "protected_group_open_count": 0}, indent=2))


if __name__ == "__main__":
    main()
