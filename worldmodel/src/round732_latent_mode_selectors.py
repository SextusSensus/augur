from __future__ import annotations

import numpy as np


RULES = ("probability_weighted_mean", "unweighted_mean", "unweighted_median", "minimum_utility", "worst_three_cvar", "maximum_utility", "mean_plus_one_std", "mean_plus_two_std", "aligned_scenario_vote_count", "aligned_scenario_minimax_regret")


def selector_scores(utilities: np.ndarray, probabilities: np.ndarray) -> dict[str, np.ndarray]:
    """utilities/probabilities: [members, states, candidates, modes]."""
    if utilities.ndim != 4 or utilities.shape != probabilities.shape or utilities.shape[0] != 3 or utilities.shape[2:] != (8, 3): raise ValueError("latent selector tensor shapes differ")
    weights = probabilities / probabilities.sum(axis=-1, keepdims=True); flat = utilities.transpose(1, 2, 0, 3).reshape(len(utilities[0]), 8, 9)
    expected = np.mean(np.sum(weights * utilities, axis=-1), axis=0); mean = flat.mean(-1); std = flat.std(-1); sorted_values = np.sort(flat, axis=-1)
    scenario = utilities.transpose(1, 0, 3, 2).reshape(len(utilities[0]), 9, 8); votes = np.zeros((len(utilities[0]), 8), dtype=np.float64)
    winners = scenario.argmax(-1)
    for state in range(len(votes)):
        for winner in winners[state]: votes[state, winner] += 1
    regrets = scenario.max(-1, keepdims=True) - scenario; minimax_regret = -regrets.max(axis=1)
    return {"probability_weighted_mean": expected, "unweighted_mean": mean, "unweighted_median": np.median(flat, axis=-1), "minimum_utility": flat.min(-1), "worst_three_cvar": sorted_values[..., :3].mean(-1), "maximum_utility": flat.max(-1), "mean_plus_one_std": mean + std, "mean_plus_two_std": mean + 2 * std, "aligned_scenario_vote_count": votes, "aligned_scenario_minimax_regret": minimax_regret}


__all__ = ["RULES", "selector_scores"]
