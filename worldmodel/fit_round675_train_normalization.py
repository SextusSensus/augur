from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_train_normalization.json"
TENSOR_MANIFEST_PATH = ROOT / "data" / "round675-development-train" / "tensorization-manifest.json"
TENSOR_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
OUT_DIR = ROOT / "data" / "round675-development-train-normalization"
OUT_PATH = OUT_DIR / "normalization.npz"
MANIFEST_PATH = OUT_DIR / "normalization-manifest.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def commitment(array: np.ndarray) -> str:
    x = np.ascontiguousarray(array)
    header = json.dumps({"dtype": x.dtype.str, "shape": list(x.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + x.tobytes()).hexdigest()


def statistics(values: np.ndarray, valid: np.ndarray | None, floor: float):
    x = values.astype(np.float64, copy=False)
    if valid is None:
        mean = x.mean(axis=0)
        scale = x.std(axis=0, ddof=0)
        valid_out = np.ones_like(mean, dtype=np.bool_)
    else:
        mean = np.zeros(valid.shape, dtype=np.float64)
        scale = np.ones(valid.shape, dtype=np.float64)
        for index in zip(*np.where(valid)):
            column = x[(slice(None),) + index]
            mean[index] = column.mean()
            scale[index] = column.std(ddof=0)
        valid_out = valid.copy()
    degenerate = valid_out & (scale < floor)
    scale[degenerate] = 1.0
    mean[~valid_out] = 0.0
    scale[~valid_out] = 1.0
    return mean, scale, degenerate


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("normalization fit is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    tensor_manifest = json.loads(TENSOR_MANIFEST_PATH.read_text(encoding="utf-8"))
    if tensor_manifest["tensorization_id"] != spec["tensorization_id"]:
        raise ValueError("tensorization identity mismatch")
    with np.load(TENSOR_PATH, allow_pickle=False) as data:
        state = data["state"]
        next_state = data["next_state"]
        node_mask = data["node_feature_mask"]
        edges = data["edge_features"]
        action = data["action"]
    floor = float(spec["scale_floor"])
    state_mean, state_scale, state_degenerate = statistics(state, node_mask, floor)
    delta_mean, delta_scale, delta_degenerate = statistics(next_state - state, node_mask, floor)
    edge_mean, edge_scale, edge_degenerate = statistics(edges, None, floor)
    action_mean, action_scale, action_degenerate = statistics(action, None, floor)
    quaternion_indices = spec["quaternion_component_indices"]
    state_mean[:, quaternion_indices] = 0.0
    state_scale[:, quaternion_indices] = 1.0
    state_degenerate[:, quaternion_indices] = False
    arrays64 = {
        "state_mean_float64": state_mean,
        "state_scale_float64": state_scale,
        "delta_mean_float64": delta_mean,
        "delta_scale_float64": delta_scale,
        "edge_mean_float64": edge_mean,
        "edge_scale_float64": edge_scale,
        "action_mean_float64": action_mean,
        "action_scale_float64": action_scale,
    }
    arrays = {name.replace("_float64", ""): value.astype(np.float32) for name, value in arrays64.items()}
    arrays.update({
        "node_feature_mask": node_mask,
        "state_degenerate_mask": state_degenerate,
        "delta_degenerate_mask": delta_degenerate,
        "edge_degenerate_mask": edge_degenerate,
        "action_degenerate_mask": action_degenerate,
    })
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(OUT_PATH, **arrays)
    manifest = {
        "schema_version": 1,
        "round": 675,
        "fit_role": "development_train",
        "tensorization_id": tensor_manifest["tensorization_id"],
        "source_rows": int(state.shape[0]),
        "float64_precast_commitments": {name: commitment(value) for name, value in arrays64.items()},
        "output_arrays": {name: {"shape": list(value.shape), "dtype": value.dtype.str, "commitment": commitment(value)} for name, value in arrays.items()},
        "degenerate_counts": {
            "state": int(state_degenerate.sum()),
            "delta": int(delta_degenerate.sum()),
            "edge": int(edge_degenerate.sum()),
            "action": int(action_degenerate.sum())
        },
        "normalization_npz_sha256": hashlib.sha256(OUT_PATH.read_bytes()).hexdigest(),
        "protected_open_count": 0,
        "training_started": False,
    }
    manifest["normalization_id"] = canonical(manifest)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ["normalization_id", "source_rows", "degenerate_counts", "protected_open_count", "training_started"]}, indent=2))


if __name__ == "__main__":
    main()
