from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
CAMPAIGN_EVIDENCE_PATH = ROOT / "build-round676-training" / "completed-campaign-verification.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
HDF5_POLICY_PATH = ROOT / "specs" / "round676_hdf5_train_only_audit.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
OBJECTIVE_POLICY_PATH = ROOT / "specs" / "round675_physics_objective.json"
RANKING_POLICY_PATH = ROOT / "specs" / "round676_ranking_objective.json"
NORM_MANIFEST_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization-manifest.json"
OUT_DIR = ROOT / "build-round676-evaluation"
OUT_PATH = OUT_DIR / "evaluation-custody.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("Round 676 evaluation custody is one-shot")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    campaign_evidence = json.loads(CAMPAIGN_EVIDENCE_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    hdf5_policy = json.loads(HDF5_POLICY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    objective_policy = json.loads(OBJECTIVE_POLICY_PATH.read_text(encoding="utf-8"))
    ranking_policy = json.loads(RANKING_POLICY_PATH.read_text(encoding="utf-8"))
    normalization = json.loads(NORM_MANIFEST_PATH.read_text(encoding="utf-8"))
    if not campaign_evidence["passed"] or campaign_evidence["evidence_id"] != "79bc85e0f1b53f29dc14411bbd5323031eec6780e6e2f474b66619ab0da8da25":
        raise ValueError("training campaign evidence differs")

    models = []
    for run in campaign["runs"]:
        terminal_path = ROOT / "build-round676-training" / "runs" / run["id"] / "terminal-result.json"
        verification_path = terminal_path.parent / "verification.json"
        terminal = json.loads(terminal_path.read_text(encoding="utf-8"))
        verification = json.loads(verification_path.read_text(encoding="utf-8"))
        checkpoint_path = terminal_path.parent / terminal["terminal_checkpoint"]["path"]
        if not verification["passed"] or verification["result_id"] != terminal["result_id"]:
            raise ValueError(f"run verification differs: {run['id']}")
        if sha(checkpoint_path) != terminal["terminal_checkpoint"]["sha256"]:
            raise ValueError(f"checkpoint custody differs: {run['id']}")
        models.append({
            "run_id": run["id"],
            "kind": run["kind"],
            "mode": run["mode"],
            "task_scope": run["task_scope"],
            "ranking_enabled": run["ranking_enabled"],
            "terminal_result_path": str(terminal_path.relative_to(ROOT)).replace("\\", "/"),
            "terminal_result_sha256": sha(terminal_path),
            "result_id": terminal["result_id"],
            "verification_evidence_id": verification["evidence_id"],
            "checkpoint_path": str(checkpoint_path.relative_to(ROOT)).replace("\\", "/"),
            "checkpoint_sha256": sha(checkpoint_path),
            "parameter_hash": terminal["terminal_parameter_hash"],
        })

    role_ids = {
        env_id: {
            role: [int(row["episode_id"]) for row in rows]
            for role, rows in task_roles.items()
            if role != "development_train"
        }
        for env_id, task_roles in roles["assignments"].items()
    }
    sources = {}
    for env_id, row in family["task_files"].items():
        hdf5_path = ROOT / row["h5"]
        metadata_path = ROOT / row["metadata"]
        sources[env_id] = {
            "hdf5_path": row["h5"],
            "hdf5_sha256": sha(hdf5_path),
            "expected_hdf5_sha256": hdf5_policy["hdf5_sha256"][env_id],
            "metadata_path": row["metadata"],
            "metadata_sha256": sha(metadata_path),
            "role_inventory_metadata_sha256": roles["inventories"][env_id]["metadata_sha256"],
        }

    custody = {
        "schema_version": 1,
        "round": 676,
        "gate": "evaluation_custody",
        "training_campaign_evidence_id": campaign_evidence["evidence_id"],
        "role_commitment_id": roles["role_commitment_id"],
        "round675_overlap_count": roles["round675_overlap_count"],
        "model_policy_sha256": sha(MODEL_POLICY_PATH),
        "model_implementation_sha256": model_policy["implementation_sha256"],
        "objective_policy_sha256": sha(OBJECTIVE_POLICY_PATH),
        "objective_implementation_sha256": objective_policy["implementation_sha256"],
        "ranking_policy_sha256": sha(RANKING_POLICY_PATH),
        "ranking_implementation_sha256": ranking_policy["implementation_sha256"],
        "normalization_id": normalization["normalization_id"],
        "normalization_npz_path": "data/round676-development-train-normalization/normalization.npz",
        "normalization_npz_sha256": normalization["normalization_npz_sha256"],
        "models": models,
        "sources": sources,
        "role_episode_ids": role_ids,
        "calibration_episode_count": sum(len(task["development_calibration"]) for task in role_ids.values()),
        "protected_episode_count": sum(len(rows) for task in role_ids.values() for role, rows in task.items() if role != "development_calibration"),
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "inference_performed": False,
        "thresholds_fitted": False,
        "model_selection_allowed": False,
        "checkpoint_selection": "frozen terminal checkpoints only",
        "claim_boundary": "Custody only; no calibration/test value, inference, threshold, capability, hardware, safety, deployment, or physical authority.",
    }
    custody["custody_id"] = canonical(custody)
    OUT_DIR.mkdir(parents=True)
    OUT_PATH.write_text(json.dumps(custody, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "custody_id": custody["custody_id"],
        "models": len(models),
        "calibration_episodes": custody["calibration_episode_count"],
        "protected_episodes": custody["protected_episode_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
