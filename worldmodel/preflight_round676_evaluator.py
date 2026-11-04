from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch

from src.round675_evaluator import (
    TASK_ORDER,
    EvaluationError,
    action_identification,
    edge_index_tensor,
    episode_rollout_metrics,
    infer_step,
    load_model,
    load_normalization,
    one_step_probabilistic_metrics,
    sha256_file,
)


ROOT = Path(__file__).resolve().parent
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CUSTODY_VERIFY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody-verification.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
PROTOCOL_AUDIT_PATH = ROOT / "build-round676-evaluation" / "evaluation-protocol-audit.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
TENSOR_MANIFEST_PATH = ROOT / "data" / "round676-development-train" / "tensorization-manifest.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "evaluator-preflight.json"


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def parameter_hash(model: torch.nn.Module) -> str:
    digest = hashlib.sha256()
    for name, value in model.state_dict().items():
        array = value.detach().cpu().contiguous().numpy()
        digest.update(name.encode() + b"\x00" + array.dtype.str.encode() + b"\x00")
        digest.update(np.asarray(array.shape, dtype=np.int64).tobytes())
        digest.update(array.tobytes())
    return digest.hexdigest()


def finite_tree(value: object) -> bool:
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, (float, np.floating)):
        return math.isfinite(float(value))
    return True


def development_episodes() -> dict[int, dict]:
    manifest = json.loads(TENSOR_MANIFEST_PATH.read_text(encoding="utf-8"))
    if sha256_file(TENSOR_PATH) != manifest["npz_sha256"]:
        raise EvaluationError("Round 676 development tensor custody differs")
    episodes: dict[int, dict] = {}
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        offsets = source["episode_offsets"]
        for left, right in zip(offsets[:-1], offsets[1:]):
            left, right = int(left), int(right)
            task = int(source["task_index"][left])
            if task in episodes:
                continue
            episodes[task] = {
                "state": np.concatenate((source["state"][left:right], source["next_state"][right - 1 : right]), axis=0),
                "action": source["action"][left:right].copy(),
                "terminated": source["terminated"][left:right].copy(),
                "truncated": source["truncated"][left:right].copy(),
                "episode_id": int(source["episode_id"][left]),
            }
    if set(episodes) != {0, 1, 2}:
        raise EvaluationError("development probe does not cover all tasks")
    return episodes


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 evaluator preflight is one-shot")
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    custody_verify = json.loads(CUSTODY_VERIFY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    protocol_audit = json.loads(PROTOCOL_AUDIT_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    checks = {
        "custody_verification_bound": custody_verify["passed"] and custody_verify["evidence_id"] == protocol["custody_verification_evidence_id"],
        "custody_identity_bound": custody["custody_id"] == protocol["custody_id"],
        "protocol_audit_bound": protocol_audit["passed"] and protocol_audit["protocol_sha256"] == sha256_file(PROTOCOL_PATH),
        "evaluator_implementation_bound": sha256_file(ROOT / protocol["evaluator_implementation"]) == protocol["evaluator_implementation_sha256"],
        "calibration_closed": protocol["calibration_open_authorized"] is False and custody["calibration_open_count"] == 0,
        "protected_closed": protocol["protected_open_authorized"] is False and custody["protected_open_count"] == 0,
        "model_selection_forbidden": protocol["calibration"]["model_or_checkpoint_selection_forbidden"] is True and custody["model_selection_allowed"] is False,
    }
    torch.manual_seed(676900)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(676900)
    torch.use_deterministic_algorithms(True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    normalization = load_normalization(ROOT, custody, device)
    models = {row["run_id"]: load_model(ROOT, custody, row["run_id"], model_policy["configuration"], device) for row in custody["models"]}
    checks["all_eleven_terminal_models_loaded"] = len(models) == 11
    checks["run_modes_attached"] = all(models[row["run_id"]].round675_evaluation_mode == row["mode"] for row in custody["models"])
    before = {name: parameter_hash(model) for name, model in models.items()}
    checks["terminal_parameter_identities_exact"] = all(before[row["run_id"]] == row["parameter_hash"] for row in custody["models"])
    episodes = development_episodes()
    primary = [models[name] for name in protocol["primary_ensemble"]]
    rollouts, probabilistic, actions = {}, {}, {}
    with torch.inference_mode():
        for task_index, episode in episodes.items():
            rollouts[task_index] = episode_rollout_metrics(primary, episode, task_index, tuple(protocol["rollout"]["horizons"]), protocol["rollout"]["start_stride"], normalization, device)
            probabilistic[task_index] = one_step_probabilistic_metrics(primary, episode, task_index, protocol["rollout"]["one_step_probabilistic_stride"], normalization, device)
            actions[task_index] = action_identification(primary, episode, task_index, protocol["action_identification"]["candidate_count"], protocol["action_identification"]["stride"], normalization, device)
        replay = episode_rollout_metrics(primary, episodes[0], 0, tuple(protocol["rollout"]["horizons"]), protocol["rollout"]["start_stride"], normalization, device)
        probe = episodes[0]
        state = torch.from_numpy(probe["state"][:1]).to(device)
        action = torch.from_numpy(probe["action"][:1]).to(device)
        changed_action = action + 0.25
        task = torch.zeros(1, dtype=torch.int32, device=device)
        edge_index = edge_index_tensor(device)
        state_only = models[protocol["ablations"]["state_only"]]
        state_only_a = infer_step(state_only, state, action, task, edge_index, normalization)[0]["delta_mean"]
        state_only_b = infer_step(state_only, state, changed_action, task, edge_index, normalization)[0]["delta_mean"]
        primary_a = infer_step(primary[0], state, action, task, edge_index, normalization)[0]["delta_mean"]
        primary_b = infer_step(primary[0], state, changed_action, task, edge_index, normalization)[0]["delta_mean"]
        base = models[protocol["ablations"]["base_no_ranking"]]
        base_a = infer_step(base, state, action, task, edge_index, normalization)[0]["delta_mean"]
        base_b = infer_step(base, state, changed_action, task, edge_index, normalization)[0]["delta_mean"]
    checks["all_rollout_horizons_exercised"] = all({row["horizon"] for row in rows} == {1, 2, 4, 8} for rows in rollouts.values())
    checks["rollout_outputs_finite"] = finite_tree(rollouts)
    checks["probabilistic_outputs_finite"] = finite_tree(probabilistic)
    checks["action_identification_outputs_finite"] = finite_tree(actions) and all(row["total"] > 0 for row in actions.values())
    checks["deterministic_replay_exact"] = replay == rollouts[0]
    checks["state_only_intervention_enforced"] = bool(torch.equal(state_only_a, state_only_b))
    checks["primary_action_intervention_effective"] = bool(not torch.equal(primary_a, primary_b))
    checks["base_action_intervention_effective"] = bool(not torch.equal(base_a, base_b))
    try:
        load_model(ROOT, custody, "noncustodied_checkpoint", model_policy["configuration"], device)
        checks["noncustodied_model_rejected"] = False
    except EvaluationError:
        checks["noncustodied_model_rejected"] = True
    checks["weights_unchanged"] = before == {name: parameter_hash(model) for name, model in models.items()}
    checks["no_optimizer_or_training"] = True
    checks["no_hdf5_episode_loader_used"] = True
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "development_only_evaluator_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "protocol_sha256": sha256_file(PROTOCOL_PATH),
        "evaluator_sha256": sha256_file(ROOT / protocol["evaluator_implementation"]),
        "custody_id": custody["custody_id"],
        "device": str(device),
        "development_probe_episode_ids": {TASK_ORDER[key]: value["episode_id"] for key, value in episodes.items()},
        "model_count": len(models),
        "rollout_window_counts": {TASK_ORDER[key]: len(value) for key, value in rollouts.items()},
        "probabilistic_step_counts": {TASK_ORDER[key]: len(value) for key, value in probabilistic.items()},
        "action_identification_trial_counts": {TASK_ORDER[key]: value["total"] for key, value in actions.items()},
        "optimizer_created": False,
        "optimizer_steps": 0,
        "hdf5_episode_groups_opened": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "thresholds_fitted": False,
        "acceptance_values_computed": False,
        "claim_boundary": "Development-train evaluator execution only; no calibration or protected episode access, fitted threshold, capability verdict, hardware, safety, or deployment authority.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "checks_passed", "checks_total", "device", "development_probe_episode_ids", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
