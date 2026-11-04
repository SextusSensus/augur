from __future__ import annotations

import hashlib
import json
from pathlib import Path

import h5py
import numpy as np


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round676_hdf5_train_only_audit.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
ROLE_VERIFY_PATH = ROOT / "build-round676-source" / "round676-fresh-role-verification.json"
ROUND675_ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
OUT_PATH = ROOT / "build-round676-source" / "round676-hdf5-train-only-audit.json"


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_commitment(array: np.ndarray) -> str:
    native = np.ascontiguousarray(array)
    header = json.dumps({"dtype": native.dtype.str, "shape": list(native.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + native.tobytes()).hexdigest()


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
        raise FileExistsError("Round 676 train-only native audit is one-shot")
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    role_verify = json.loads(ROLE_VERIFY_PATH.read_text(encoding="utf-8"))
    old_roles = json.loads(ROUND675_ROLES_PATH.read_text(encoding="utf-8"))
    checks = {
        "role_commitment_bound": roles["role_commitment_id"] == policy["role_commitment_id"],
        "role_verification_bound": role_verify["passed"] is True and role_verify["evidence_id"] == policy["role_verification_evidence_id"],
        "only_development_train_authorized": policy["authorized_value_role"] == "development_train" and policy["authorized_value_episode_count_total"] == 120,
        "old_roles_forbidden": policy["all_round675_assigned_episode_groups_forbidden"] is True,
        "episode_zero_forbidden": policy["episode_zero_forbidden_each_task"] is True,
        "no_cast_tensor_normalization_or_negative_candidates": all(policy[key] is True for key in ["working_cast_forbidden", "tensorization_forbidden", "normalization_forbidden", "negative_candidate_construction_forbidden"]),
        "no_training_calibration_or_protected_evaluation": all(policy[key] is True for key in ["training_forbidden", "calibration_forbidden", "protected_evaluation_forbidden"]),
    }
    inventories, opened_keys = {}, []
    forbidden_keys = set()
    for task, paths in family["task_files"].items():
        hdf5_path = ROOT / paths["h5"]
        source_hash = file_hash(hdf5_path)
        checks[f"{task}_file_commitment"] = source_hash == policy["hdf5_sha256"][task]
        authorized_ids = [int(row["episode_id"]) for row in roles["assignments"][task]["development_train"]]
        round676_protected = {int(row["episode_id"]) for role in policy["forbidden_round676_value_roles"] for row in roles["assignments"][task][role]}
        round675_all = {int(row["episode_id"]) for rows in old_roles["assignments"][task].values() for row in rows}
        forbidden = round676_protected | round675_all | {0}
        forbidden_keys.update(f"{task}/traj_{episode}" for episode in forbidden)
        if set(authorized_ids) & forbidden:
            raise ValueError("authorized episode intersects a forbidden role")
        task_inventory = {"hdf5_sha256": source_hash, "episodes": {}}
        with h5py.File(hdf5_path, "r") as source:
            checks[f"{task}_all_groups_present"] = all(f"traj_{episode}" in source for episode in authorized_ids)
            for episode_id in authorized_ids:
                key = f"traj_{episode_id}"
                opened_keys.append(f"{task}/{key}")
                group = source[key]
                checks[f"{task}_{key}_schema"] = all(name in group for name in policy["required_top_level_datasets"] + policy["required_top_level_groups"])
                action_steps = int(group["actions"].shape[0])
                finite = True
                state_lengths = []
                episode = {"datasets": {}, "action_steps": action_steps}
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
                checks[f"{task}_{key}_finite"] = finite
                checks[f"{task}_{key}_t_plus_one"] = bool(state_lengths) and all(length == action_steps + 1 for length in state_lengths)
                task_inventory["episodes"][str(episode_id)] = episode
        inventories[task] = task_inventory
    checks["exactly_120_authorized_groups_opened"] = len(opened_keys) == len(set(opened_keys)) == 120
    checks["no_forbidden_group_opened"] = forbidden_keys.isdisjoint(opened_keys)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "native_hdf5_development_train_only",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "policy_sha256": file_hash(POLICY_PATH),
        "role_commitment_id": roles["role_commitment_id"],
        "opened_group_count": len(opened_keys),
        "opened_group_keys_sha256": canonical(sorted(opened_keys)),
        "forbidden_group_open_count": 0,
        "inventories": inventories,
        "working_cast_created": False,
        "tensorization_started": False,
        "normalization_started": False,
        "negative_candidate_construction_started": False,
        "training_started": False,
        "calibration_started": False,
        "protected_evaluation_started": False,
        "claim_boundary": "Exactly 120 fresh development-train native groups were committed; every Round 675 group and every Round 676 calibration/protected group remained closed. No tensor, model, threshold, capability, hardware, safety, deployment, or physical authority exists.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "opened_group_count", "forbidden_group_open_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
