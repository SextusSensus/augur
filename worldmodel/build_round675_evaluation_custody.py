from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
CAMPAIGN_EVIDENCE_PATH = ROOT / "build-round675-training" / "complete-campaign-verification.json"
ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
HDF5_POLICY_PATH = ROOT / "specs" / "round675_hdf5_train_only_audit.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
OBJECTIVE_POLICY_PATH = ROOT / "specs" / "round675_physics_objective.json"
NORM_MANIFEST_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization-manifest.json"
OUT_DIR = ROOT / "build-round675-evaluation"
OUT_PATH = OUT_DIR / "evaluation-custody.json"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("evaluation custody is one-shot")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    campaign_evidence = json.loads(CAMPAIGN_EVIDENCE_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    hdf5_policy = json.loads(HDF5_POLICY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    objective_policy = json.loads(OBJECTIVE_POLICY_PATH.read_text(encoding="utf-8"))
    normalization = json.loads(NORM_MANIFEST_PATH.read_text(encoding="utf-8"))
    if not campaign_evidence["passed"] or campaign_evidence["evidence_id"] != "1136f0c756daa3f58065b4e897b88fed130a82fc031c44ae08d528221b64c659":
        raise ValueError("training campaign evidence differs")
    models = []
    for run in campaign["runs"]:
        terminal_path = ROOT / "build-round675-training" / "runs" / run["id"] / "terminal-result.json"
        terminal = json.loads(terminal_path.read_text(encoding="utf-8"))
        checkpoint_path = terminal_path.parent / terminal["terminal_checkpoint"]["path"]
        if sha(checkpoint_path) != terminal["terminal_checkpoint"]["sha256"]:
            raise ValueError(f"checkpoint custody differs: {run['id']}")
        models.append({
            "run_id": run["id"], "kind": run["kind"], "mode": run["mode"], "task_scope": run["task_scope"],
            "terminal_result_path": str(terminal_path.relative_to(ROOT)).replace("\\", "/"),
            "terminal_result_sha256": sha(terminal_path), "result_id": terminal["result_id"],
            "checkpoint_path": str(checkpoint_path.relative_to(ROOT)).replace("\\", "/"),
            "checkpoint_sha256": sha(checkpoint_path), "parameter_hash": terminal["terminal_parameter_hash"],
        })
    role_ids = {
        env_id: {
            role: [int(row["episode_id"]) for row in role_rows]
            for role, role_rows in task_roles.items() if role != "development_train"
        }
        for env_id, task_roles in roles["assignments"].items()
    }
    sources = {}
    for env_id, row in family["task_files"].items():
        h5_path = ROOT / row["h5"]
        sources[env_id] = {
            "hdf5_path": row["h5"], "hdf5_sha256": sha(h5_path),
            "expected_hdf5_sha256": hdf5_policy["hdf5_sha256"][env_id],
            "metadata_path": row["metadata"], "metadata_sha256": sha(ROOT / row["metadata"]),
        }
    custody = {
        "schema_version": 1,
        "round": 675,
        "gate": "evaluation_custody",
        "training_campaign_evidence_id": campaign_evidence["evidence_id"],
        "role_commitment_id": roles["role_commitment_id"],
        "model_policy_sha256": sha(MODEL_POLICY_PATH),
        "model_implementation_sha256": model_policy["implementation_sha256"],
        "objective_policy_sha256": sha(OBJECTIVE_POLICY_PATH),
        "objective_implementation_sha256": objective_policy["implementation_sha256"],
        "normalization_id": normalization["normalization_id"],
        "normalization_npz_path": "data/round675-development-train-normalization/normalization.npz",
        "normalization_npz_sha256": normalization["normalization_npz_sha256"],
        "models": models,
        "sources": sources,
        "role_episode_ids": role_ids,
        "calibration_episode_count": sum(len(x["development_calibration"]) for x in role_ids.values()),
        "protected_episode_count": sum(len(rows) for x in role_ids.values() for role, rows in x.items() if role != "development_calibration"),
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "inference_performed": False,
        "thresholds_fitted": False,
        "model_selection_allowed": False,
        "checkpoint_selection": "frozen terminal checkpoints only",
        "claim_boundary": "Custody only; no calibration/test value, inference, threshold, capability, hardware, or deployment authority."
    }
    custody["custody_id"] = canonical(custody)
    OUT_DIR.mkdir(parents=True)
    OUT_PATH.write_text(json.dumps(custody, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"custody_id": custody["custody_id"], "models": len(models), "calibration_episodes": custody["calibration_episode_count"], "protected_episodes": custody["protected_episode_count"]}, indent=2))


if __name__ == "__main__":
    main()
