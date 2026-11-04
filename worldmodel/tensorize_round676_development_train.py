from __future__ import annotations

import hashlib
import json
from pathlib import Path

import h5py
import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_train_tensorization.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
AUDIT_PATH = ROOT / "build-round676-source" / "round676-hdf5-train-only-audit.json"
OUT_DIR = ROOT / "data" / "round676-development-train"
TENSOR_PATH = OUT_DIR / "structured-transitions.npz"
MANIFEST_PATH = OUT_DIR / "tensorization-manifest.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_hash(array: np.ndarray) -> str:
    value = np.ascontiguousarray(array)
    header = json.dumps({"dtype": value.dtype.str, "shape": list(value.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + value.tobytes()).hexdigest()


def edge_features(states: np.ndarray, edge_index: np.ndarray) -> np.ndarray:
    result = np.empty((states.shape[0], edge_index.shape[1], 6), dtype=np.float32)
    for edge, (source, target) in enumerate(edge_index.T):
        result[:, edge, :3] = states[:, source, :3] - states[:, target, :3]
        result[:, edge, 3:] = states[:, source, 7:10] - states[:, target, 7:10]
    return result


def require_native(audit_episode: dict, leaf: str, array: np.ndarray) -> None:
    row = audit_episode["datasets"][leaf]
    if row["dtype"] != array.dtype.str or row["shape"] != list(array.shape) or row["native_commitment"] != array_hash(array):
        raise ValueError(f"native commitment differs for {leaf}")


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("Round 676 development tensorization is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    if not audit["passed"] or audit["evidence_id"] != spec["native_audit_evidence_id"]:
        raise ValueError("native audit differs")
    edge_pairs = [(source, target) for source in range(4) for target in range(4) if source != target]
    edge_index = np.asarray(edge_pairs, dtype=np.int32).T
    mask = np.zeros((4, 31), dtype=np.bool_)
    mask[0] = True
    mask[1:, :13] = True
    collected = {name: [] for name in ["state", "next_state", "action", "task_index", "episode_id", "step_index", "terminated", "truncated"]}
    offsets = [0]
    opened = []
    for task in sorted(spec["task_index"], key=spec["task_index"].get):
        mapping = spec["task_node_mapping"][task]
        hdf5_path = ROOT / family["task_files"][task]["h5"]
        with h5py.File(hdf5_path, "r") as source:
            for role_row in roles["assignments"][task]["development_train"]:
                episode_id = int(role_row["episode_id"])
                key = f"traj_{episode_id}"
                opened.append(f"{task}/{key}")
                group = source[key]
                native_audit = audit["inventories"][task]["episodes"][str(episode_id)]
                action = group["actions"][...]
                require_native(native_audit, "actions", action)
                if action.dtype != np.float32 or action.ndim != 2 or action.shape[1] != 8:
                    raise ValueError("action schema differs")
                count = action.shape[0]
                state = np.zeros((count + 1, 4, 31), dtype=np.float32)
                for node, name in enumerate(spec["node_order"]):
                    leaf = f"env_states/{mapping[name]}"
                    native = group["env_states"][mapping[name]][...]
                    require_native(native_audit, leaf, native)
                    width = 31 if node == 0 else 13
                    if native.dtype != np.float32 or native.shape != (count + 1, width):
                        raise ValueError("state schema differs")
                    state[:, node, :width] = native
                terminated = group["terminated"][...]
                truncated = group["truncated"][...]
                require_native(native_audit, "terminated", terminated)
                require_native(native_audit, "truncated", truncated)
                if terminated.dtype != np.bool_ or truncated.dtype != np.bool_ or terminated.shape != (count,) or truncated.shape != (count,):
                    raise ValueError("flag schema differs")
                collected["state"].append(state[:-1])
                collected["next_state"].append(state[1:])
                collected["action"].append(action)
                collected["task_index"].append(np.full(count, spec["task_index"][task], dtype=np.int32))
                collected["episode_id"].append(np.full(count, episode_id, dtype=np.int32))
                collected["step_index"].append(np.arange(count, dtype=np.int32))
                collected["terminated"].append(terminated)
                collected["truncated"].append(truncated)
                offsets.append(offsets[-1] + count)
    arrays = {name: np.concatenate(values) for name, values in collected.items()}
    arrays.update({"node_feature_mask": mask, "edge_index": edge_index, "episode_offsets": np.asarray(offsets, dtype=np.int32)})
    arrays["edge_features"] = edge_features(arrays["state"], edge_index)
    arrays["next_edge_features"] = edge_features(arrays["next_state"], edge_index)
    for name, shape in spec["output_arrays"].items():
        if list(arrays[name].shape) != shape:
            raise ValueError(f"shape differs for {name}: {arrays[name].shape}")
    if not all(np.isfinite(value).all() for value in arrays.values() if np.issubdtype(value.dtype, np.floating)):
        raise ValueError("tensor contains nonfinite values")
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(TENSOR_PATH, **arrays)
    manifest = {
        "schema_version": 1,
        "round": 676,
        "role": "development_train",
        "source_native_audit_evidence_id": audit["evidence_id"],
        "role_commitment_id": roles["role_commitment_id"],
        "opened_group_count": len(opened),
        "opened_group_keys_sha256": canonical(sorted(opened)),
        "forbidden_group_open_count": 0,
        "arrays": {name: {"shape": list(value.shape), "dtype": value.dtype.str, "commitment": array_hash(value)} for name, value in arrays.items()},
        "npz_sha256": hashlib.sha256(TENSOR_PATH.read_bytes()).hexdigest(),
        "native_commitments_rechecked_before_copy": True,
        "normalization_applied": False,
        "negative_candidates_constructed": False,
        "training_started": False,
        "visual_or_outcome_fields_used": False,
    }
    manifest["tensorization_id"] = canonical(manifest)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"tensorization_id": manifest["tensorization_id"], "transitions": arrays["state"].shape[0], "episodes": len(offsets) - 1, "forbidden_group_open_count": 0}, indent=2))


if __name__ == "__main__":
    main()
