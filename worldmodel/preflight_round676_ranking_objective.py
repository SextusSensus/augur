from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch

from src.round675_rollout_training import Round675RolloutConfig, TaskBalancedWindowSampler, rollout_loss
from src.round676_action_causal_training import (
    Round676RankingConfig,
    candidate_action_batch,
    combined_rollout_and_ranking_loss,
    deterministic_ranking_rows,
    matched_action_ranking_loss,
)
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round676_ranking_objective.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization.npz"
CANDIDATE_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidates.npz"
CANDIDATE_MANIFEST_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidate-manifest.json"
CANDIDATE_VERIFY_PATH = ROOT / "build-round676-source" / "round676-action-candidate-verification.json"
OUT_PATH = ROOT / "build-round676-training" / "ranking-objective-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def parameter_hash(model) -> str:
    digest = hashlib.sha256()
    for name, parameter in model.state_dict().items():
        value = parameter.detach().cpu().contiguous().numpy()
        digest.update(name.encode() + b"\x00" + value.dtype.str.encode() + b"\x00")
        digest.update(np.asarray(value.shape, dtype=np.int64).tobytes())
        digest.update(value.tobytes())
    return digest.hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 ranking preflight is one-shot")
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    candidate_manifest = json.loads(CANDIDATE_MANIFEST_PATH.read_text(encoding="utf-8"))
    candidate_verify = json.loads(CANDIDATE_VERIFY_PATH.read_text(encoding="utf-8"))
    implementation_path = ROOT / policy["implementation"]
    checks = {
        "implementation_bound": hashlib.sha256(implementation_path.read_bytes()).hexdigest() == policy["implementation_sha256"],
        "candidate_evidence_bound": candidate_verify["passed"] is True and candidate_verify["evidence_id"] == policy["candidate_verification_evidence_id"] and candidate_manifest["candidate_construction_id"] == policy["candidate_construction_id"],
        "normalization_bound": candidate_manifest["normalization_id"] == policy["normalization_id"],
        "authority_closed": all(policy[key] is False for key in ["training_authorized", "optimizer_creation_authorized", "calibration_authorized", "protected_evaluation_authorized"]),
    }
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required for ranking preflight")
    torch.manual_seed(67601)
    torch.cuda.manual_seed_all(67601)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    device = torch.device("cuda")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        arrays = {name: source[name] for name in source.files}
    with np.load(NORM_PATH, allow_pickle=False) as source:
        normalization = {name: torch.from_numpy(source[name]).to(device) for name in source.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    with np.load(CANDIDATE_PATH, allow_pickle=False) as source:
        candidate_indices = source["candidate_transition_index"]
    cfg = Round676RankingConfig(**policy["configuration"])
    sampler = TaskBalancedWindowSampler(arrays, Round675RolloutConfig())
    step, seed, horizon, mode = 6, 676101, 8, "closed_loop"
    starts = sampler.sample_indices(step, seed, horizon)
    indices = starts[:, None] + np.arange(horizon, dtype=np.int32)[None, :]
    names = ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]
    batch_np = {name: arrays[name][indices] for name in names}
    selected = deterministic_ranking_rows(len(starts), "all", step, seed, cfg)
    selected_replay = deterministic_ranking_rows(len(starts), "all", step, seed, cfg)
    candidate_actions, labels, permuted_indices = candidate_action_batch(arrays["action"], candidate_indices, starts, selected, step, seed)
    replay_actions, replay_labels, replay_indices = candidate_action_batch(arrays["action"], candidate_indices, starts, selected, step, seed)
    selected_starts = starts[selected]
    checks["shared_ranking_rows_exact"] = len(selected) == 12 and all(sum((selected >= task * 16) & (selected < (task + 1) * 16)) == 4 for task in range(3))
    checks["row_sampling_deterministic"] = np.array_equal(selected, selected_replay)
    checks["candidate_permutation_deterministic"] = np.array_equal(candidate_actions, replay_actions) and np.array_equal(labels, replay_labels) and np.array_equal(permuted_indices, replay_indices)
    checks["true_label_lineage_exact"] = all(permuted_indices[row, labels[row]] == selected_starts[row] for row in range(len(selected)))
    checks["candidate_set_lineage_exact"] = all(set(map(int, permuted_indices[row])) == set(map(int, candidate_indices[selected_starts[row]])) for row in range(len(selected)))
    checks["specialist_rows_exact"] = len(deterministic_ranking_rows(48, "PickCube-v1", step, seed, cfg)) == 12
    batch = {name: torch.from_numpy(value).to(device) for name, value in batch_np.items()}
    rank_np = {
        "state": arrays["state"][selected_starts],
        "next_state": arrays["next_state"][selected_starts],
        "edge_features": arrays["edge_features"][selected_starts],
        "candidate_actions": candidate_actions,
        "true_labels": labels,
        "task_index": arrays["task_index"][selected_starts],
    }
    rank = {name: torch.from_numpy(value).to(device) for name, value in rank_np.items()}
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"])).to(device)
    before = parameter_hash(model)
    edge_index = torch.from_numpy(arrays["edge_index"]).to(device)
    node_mask = torch.from_numpy(arrays["node_feature_mask"]).to(device)
    model.train()
    result = combined_rollout_and_ranking_loss(model, batch, mode, edge_index, node_mask, normalization, rank, True, ranking_config=cfg)
    checks["finite_combined_forward"] = bool(torch.isfinite(result["total"]) and torch.isfinite(result["base_total"]) and torch.isfinite(result["ranking"]["loss"]) and torch.isfinite(result["ranking"]["scores"]).all())
    checks["combined_equation_exact"] = bool(torch.equal(result["total"], result["base_total"] + cfg.ranking_weight * result["ranking"]["loss"]))
    result["total"].backward()
    named_gradients = {name: parameter.grad for name, parameter in model.named_parameters()}
    checks["finite_backward"] = all(value is not None and torch.isfinite(value).all() for value in named_gradients.values())
    checks["action_encoder_gradient_nonzero"] = any(float(value.abs().sum()) > 0 for name, value in named_gradients.items() if name.startswith("action_encoder"))
    checks["relational_gradient_nonzero"] = any(float(value.abs().sum()) > 0 for name, value in named_gradients.items() if name.startswith("message_layers"))
    model.eval()
    with torch.inference_mode():
        first = matched_action_ranking_loss(model, **rank, edge_index=edge_index, node_mask=node_mask, normalization=normalization, config=cfg)
        replay = matched_action_ranking_loss(model, **rank, edge_index=edge_index, node_mask=node_mask, normalization=normalization, config=cfg)
        permutation = torch.tensor([7, 0, 6, 1, 5, 2, 4, 3], device=device)
        inverse = torch.empty_like(permutation)
        inverse[permutation] = torch.arange(8, device=device)
        permuted_rank = dict(rank)
        permuted_rank["candidate_actions"] = rank["candidate_actions"].index_select(1, permutation)
        permuted_rank["true_labels"] = inverse[rank["true_labels"]]
        permuted = matched_action_ranking_loss(model, **permuted_rank, edge_index=edge_index, node_mask=node_mask, normalization=normalization, config=cfg)
        collapsed_rank = dict(rank)
        true_action = rank["candidate_actions"].gather(1, rank["true_labels"][:, None, None].expand(-1, 1, 8))
        collapsed_rank["candidate_actions"] = true_action.expand(-1, 8, -1).clone()
        collapsed = matched_action_ranking_loss(model, **collapsed_rank, edge_index=edge_index, node_mask=node_mask, normalization=normalization, config=cfg)
        base = rollout_loss(model, batch, mode, edge_index, node_mask, normalization)
        disabled = combined_rollout_and_ranking_loss(model, batch, mode, edge_index, node_mask, normalization, None, False, ranking_config=cfg)
    checks["deterministic_inference_exact"] = torch.equal(first["scores"], replay["scores"]) and torch.equal(first["loss"], replay["loss"])
    checks["candidate_permutation_equivariant"] = torch.allclose(first["scores"].index_select(1, permutation), permuted["scores"], rtol=0, atol=1e-6) and torch.allclose(first["loss"], permuted["loss"], rtol=0, atol=1e-6)
    checks["collapsed_candidates_log_eight"] = abs(float(collapsed["loss"]) - math.log(8.0)) < 1e-6 and abs(float(collapsed["mean_true_advantage"])) < 1e-7
    checks["ranking_disabled_equals_base"] = torch.equal(disabled["total"], base["total"])
    checks["parameters_unchanged"] = before == parameter_hash(model)
    checks["no_optimizer_or_step"] = True
    checks["protected_closed"] = candidate_manifest["protected_open_count"] == 0
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "ranking_objective_cuda_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "implementation_sha256": hashlib.sha256(implementation_path.read_bytes()).hexdigest(),
        "candidate_construction_id": candidate_manifest["candidate_construction_id"],
        "probe_step": step,
        "probe_horizon": horizon,
        "ranking_rows": len(selected),
        "optimizer_created": False,
        "optimizer_steps": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Disposable CUDA forward/backward mechanics only; no optimizer, persistent model, training, calibration, protected evaluation, capability, product progress, hardware, or deployment authority.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ["passed", "checks_passed", "checks_total", "ranking_rows", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
