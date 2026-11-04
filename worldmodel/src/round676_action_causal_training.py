"""Train-only matched-action ranking layered on Round 675 physical rollouts."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F

from .round675_physics_objective import normalize_inputs, normalized_delta_target
from .round675_rollout_training import rollout_loss


@dataclass(frozen=True)
class Round676RankingConfig:
    candidate_count: int = 8
    temperature: float = 0.1
    ranking_weight: float = 0.1
    ranking_rows_per_task: int = 4
    specialist_ranking_rows: int = 12


def deterministic_ranking_rows(batch_size: int, task_scope: str, step: int, seed: int, config: Round676RankingConfig | None = None) -> np.ndarray:
    cfg = config or Round676RankingConfig()
    if task_scope == "all":
        if batch_size % 3:
            raise ValueError("shared batch is not task balanced")
        block = batch_size // 3
        rows = []
        for task in range(3):
            rng = np.random.default_rng(np.random.SeedSequence([676, seed, step, task]))
            local = rng.choice(block, size=cfg.ranking_rows_per_task, replace=False)
            rows.extend((task * block + local).tolist())
        return np.asarray(rows, dtype=np.int32)
    rng = np.random.default_rng(np.random.SeedSequence([676, seed, step, 3]))
    return np.asarray(rng.choice(batch_size, size=cfg.specialist_ranking_rows, replace=False), dtype=np.int32)


def candidate_action_batch(
    action: np.ndarray,
    candidate_transition_index: np.ndarray,
    starts: np.ndarray,
    selected_batch_rows: np.ndarray,
    step: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    selected_starts = starts[selected_batch_rows]
    canonical_indices = candidate_transition_index[selected_starts]
    candidate_actions = action[canonical_indices].copy()
    labels = np.empty(len(selected_starts), dtype=np.int64)
    permuted_indices = np.empty_like(canonical_indices)
    for row, global_start in enumerate(selected_starts):
        rng = np.random.default_rng(np.random.SeedSequence([676, seed, step, int(global_start)]))
        permutation = rng.permutation(canonical_indices.shape[1])
        candidate_actions[row] = candidate_actions[row, permutation]
        permuted_indices[row] = canonical_indices[row, permutation]
        labels[row] = int(np.flatnonzero(permutation == 0)[0])
    return candidate_actions, labels, permuted_indices


def matched_action_ranking_loss(
    model,
    state,
    next_state,
    edge_features,
    candidate_actions,
    true_labels,
    task_index,
    edge_index,
    node_mask,
    normalization,
    config: Round676RankingConfig | None = None,
):
    cfg = config or Round676RankingConfig()
    batch, candidates = candidate_actions.shape[:2]
    if candidates != cfg.candidate_count or true_labels.shape != (batch,):
        raise ValueError("candidate ranking shape differs")
    expanded_state = state[:, None].expand(-1, candidates, -1, -1).reshape(batch * candidates, *state.shape[1:])
    expanded_next = next_state[:, None].expand(-1, candidates, -1, -1).reshape(batch * candidates, *next_state.shape[1:])
    expanded_edges = edge_features[:, None].expand(-1, candidates, -1, -1).reshape(batch * candidates, *edge_features.shape[1:])
    flat_actions = candidate_actions.reshape(batch * candidates, candidate_actions.shape[-1])
    expanded_task = task_index[:, None].expand(-1, candidates).reshape(batch * candidates)
    state_n, edge_n, action_n, mask = normalize_inputs(expanded_state, expanded_edges, flat_actions, normalization)
    output = model(state_n, node_mask, edge_index, edge_n, action_n, expanded_task)
    target = normalized_delta_target(expanded_state, expanded_next, normalization)
    component_error = (output["delta_mean"] - target).square() * mask
    scores = (component_error.sum(dim=(1, 2)) / mask.sum()).reshape(batch, candidates)
    logits = -scores / cfg.temperature
    loss = F.cross_entropy(logits, true_labels.long())
    true_scores = scores.gather(1, true_labels[:, None]).squeeze(1)
    true_mask = F.one_hot(true_labels.long(), num_classes=candidates).bool()
    best_alternative = scores.masked_fill(true_mask, torch.inf).min(dim=1).values
    advantage = best_alternative - true_scores
    accuracy = (scores.argmin(dim=1) == true_labels).to(scores.dtype).mean()
    return {
        "loss": loss,
        "scores": scores,
        "accuracy": accuracy,
        "mean_true_advantage": advantage.mean(),
        "true_scores": true_scores,
        "best_alternative_scores": best_alternative,
    }


def combined_rollout_and_ranking_loss(
    model,
    batch,
    mode: str,
    edge_index,
    node_mask,
    normalization,
    ranking_batch: dict[str, torch.Tensor] | None,
    ranking_enabled: bool,
    state_only: bool = False,
    objective_config=None,
    ranking_config: Round676RankingConfig | None = None,
):
    cfg = ranking_config or Round676RankingConfig()
    base = rollout_loss(model, batch, mode, edge_index, node_mask, normalization, state_only=state_only, objective_config=objective_config)
    components = dict(base["components"])
    if ranking_enabled:
        if ranking_batch is None or state_only:
            raise ValueError("ranking batch is required and incompatible with state-only mode")
        ranking = matched_action_ranking_loss(
            model,
            ranking_batch["state"],
            ranking_batch["next_state"],
            ranking_batch["edge_features"],
            ranking_batch["candidate_actions"],
            ranking_batch["true_labels"],
            ranking_batch["task_index"],
            edge_index,
            node_mask,
            normalization,
            cfg,
        )
        total = base["total"] + cfg.ranking_weight * ranking["loss"]
        components.update({
            "matched_action_ranking": ranking["loss"],
            "matched_action_accuracy": ranking["accuracy"],
            "matched_action_mean_true_advantage": ranking["mean_true_advantage"],
        })
    else:
        total = base["total"]
        ranking = None
        zero = total.detach() * 0.0
        components.update({
            "matched_action_ranking": zero,
            "matched_action_accuracy": zero,
            "matched_action_mean_true_advantage": zero,
        })
    return {
        "total": total,
        "base_total": base["total"],
        "components": components,
        "ranking": ranking,
        "terminal_predicted_state": base["terminal_predicted_state"],
    }


__all__ = [
    "Round676RankingConfig",
    "candidate_action_batch",
    "combined_rollout_and_ranking_loss",
    "deterministic_ranking_rows",
    "matched_action_ranking_loss",
]
