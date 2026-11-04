from __future__ import annotations

import numpy as np

from train_select_round729_nested_dynamics import metrics


def entropy(probability: np.ndarray) -> float:
    value = probability.reshape(-1); return float(-np.sum(value * np.log(np.maximum(value, 1e-30))))


def evaluate_filter(data: dict[str, np.ndarray], temperature: float, persistence: float) -> dict:
    if temperature <= 0 or not 0 <= persistence <= 1: raise ValueError("belief hyperparameters differ")
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(len(data["step_index"]))}; posterior_by_row: dict[int, np.ndarray] = {}; scores = np.zeros_like(data["utility_target"], dtype=np.float64); before_entropy, after_entropy, action_match_errors = [], [], []
    uniform = np.full((3, 3), 1 / 9, dtype=np.float64)
    order = sorted(range(len(data["step_index"])), key=lambda i: (int(data["episode_seed"][i]), int(data["step_index"][i])))
    for i in order:
        step = int(data["step_index"][i])
        if step == 0:
            posterior = uniform.copy()
        else:
            previous = lookup[(int(data["episode_seed"][i]), step - 1)]; prior = persistence * posterior_by_row[previous] + (1 - persistence) * uniform; before_entropy.append(entropy(prior))
            differences = np.max(np.abs(data["candidate_actions"][previous] - data["previous_action"][i][None]), axis=1); executed = int(np.argmin(differences)); action_match_errors.append(float(differences[executed]))
            predicted = data["mode_successors"][:, previous, executed]  # [member, mode, state]
            observed = data["current_state"][i].reshape(-1); active = data["current_state_mask"][i]; scale = data["member_residual_scale"][:, None, :]
            error = np.mean((((predicted - observed[None, None]) / scale)[:, :, active]) ** 2, axis=-1); log_posterior = np.log(np.maximum(prior, 1e-30)) - error / temperature; log_posterior -= np.max(log_posterior); posterior = np.exp(log_posterior); posterior /= posterior.sum(); after_entropy.append(entropy(posterior))
        posterior_by_row[i] = posterior
        candidate_weight = posterior[:, None, :] * data["mode_probabilities"][:, i]; candidate_weight /= np.maximum(candidate_weight.sum(axis=(0, 2), keepdims=True), 1e-30)
        scores[i] = np.sum(candidate_weight * data["mode_utilities"][:, i], axis=(0, 2))
    result = metrics(scores, data["utility_target"]); result.update({"temperature": temperature, "persistence": persistence, "mean_prior_entropy": float(np.mean(before_entropy)), "mean_posterior_entropy": float(np.mean(after_entropy)), "mean_entropy_decrease": float(np.mean(np.asarray(before_entropy) - np.asarray(after_entropy))), "maximum_executed_action_match_error": max(action_match_errors, default=0.0)})
    return result


__all__ = ["entropy", "evaluate_filter"]
