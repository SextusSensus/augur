from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import h5py
import numpy as np


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round675_hdf5_train_only_audit.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
ROLE_VERIFY_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment-verification.json"
OUT_PATH = ROOT / "build-round675-source" / "round675-hdf5-train-only-audit.json"


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_commitment(array: np.ndarray) -> str:
    native = np.ascontiguousarray(array)
    header = json.dumps({"dtype": native.dtype.str, "shape": list(native.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + native.tobytes(order="C")).hexdigest()


def leaf_datasets(group: h5py.Group, prefix: str = ""):
    for name in sorted(group.keys()):
        item = group[name]
        path = f"{prefix}/{name}" if prefix else name
        if isinstance(item, h5py.Dataset):
            yield path, item
        elif isinstance(item, h5py.Group):
            yield from leaf_datasets(item, path)


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("train-only native audit is one-shot")
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    role_verify = json.loads(ROLE_VERIFY_PATH.read_text(encoding="utf-8"))
    checks = {
        "role_commitment_bound": roles["role_commitment_id"] == policy["role_commitment_id"],
        "role_verification_bound": role_verify["passed"] and role_verify["evidence_id"] == policy["role_verification_evidence_id"],
        "only_development_train_authorized": policy["authorized_value_role"] == "development_train" and len(policy["forbidden_value_roles"]) == 5,
        "working_cast_forbidden": policy["working_cast_forbidden"] is True,
        "training_forbidden": policy["training_forbidden"] is True,
    }
    inventories = {}
    opened_keys = []
    for env_id, paths in family["task_files"].items():
        h5_path = ROOT / paths["h5"]
        actual_file_hash = file_hash(h5_path)
        checks[f"{env_id}_file_commitment"] = actual_file_hash == policy["hdf5_sha256"][env_id]
        authorized_ids = [row["episode_id"] for row in roles["assignments"][env_id]["development_train"]]
        protected_ids = {
            row["episode_id"]
            for role in policy["forbidden_value_roles"][:-1]
            for row in roles["assignments"][env_id][role]
        }
        task_inventory = {"hdf5_sha256": actual_file_hash, "episodes": {}}
        with h5py.File(h5_path, "r") as source:
            checks[f"{env_id}_all_groups_present"] = all(f"traj_{episode_id}" in source for episode_id in authorized_ids)
            for episode_id in authorized_ids:
                if episode_id in protected_ids:
                    raise ValueError("authorized/protected overlap")
                key = f"traj_{episode_id}"
                opened_keys.append(f"{env_id}/{key}")
                group = source[key]
                checks[f"{env_id}_{key}_schema"] = all(name in group for name in policy["required_top_level_datasets"] + policy["required_top_level_groups"])
                episode = {"datasets": {}}
                action_steps = int(group["actions"].shape[0])
                state_lengths = []
                finite = True
                for leaf_path, dataset in leaf_datasets(group):
                    if leaf_path.startswith("obs/") or leaf_path in {"success", "rewards"}:
                        continue
                    native = dataset[...]
                    if np.issubdtype(native.dtype, np.number):
                        finite = finite and bool(np.isfinite(native).all())
                    if leaf_path.startswith("env_states/"):
                        state_lengths.append(int(native.shape[0]))
                    episode["datasets"][leaf_path] = {
                        "dtype": native.dtype.str,
                        "shape": list(native.shape),
                        "native_commitment": array_commitment(native),
                    }
                checks[f"{env_id}_{key}_finite"] = finite
                checks[f"{env_id}_{key}_t_plus_one"] = bool(state_lengths) and all(length == action_steps + 1 for length in state_lengths)
                episode["action_steps"] = action_steps
                task_inventory["episodes"][str(episode_id)] = episode
        inventories[env_id] = task_inventory
    checks["exactly_60_authorized_groups_opened"] = len(opened_keys) == 60 and len(set(opened_keys)) == 60
    protected_keys = {
        f"{env_id}/traj_{row['episode_id']}"
        for env_id in roles["assignments"]
        for role in ["development_calibration", "within_domain_test", "stress_test", "decision_test"]
        for row in roles["assignments"][env_id][role]
    }
    checks["no_protected_group_opened"] = protected_keys.isdisjoint(opened_keys)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "native_hdf5_development_train_only",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "opened_group_count": len(opened_keys),
        "opened_group_keys_sha256": canonical(sorted(opened_keys)),
        "protected_group_open_count": 0,
        "inventories": inventories,
        "working_cast_created": False,
        "training_started": False,
        "claim_boundary": "Native development-train arrays only were committed and audited; protected arrays, tensorization, training, calibration, and evaluation remain closed."
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["passed", "checks_passed", "checks_total", "opened_group_count", "protected_group_open_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
