from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round734_bayesian_contact_mode_filter import entropy


def diagnose(data: dict[str, np.ndarray], temperature: float, persistence: float) -> dict:
    lookup = {(int(data["episode_seed"][i]), int(data["step_index"][i])): i for i in range(len(data["step_index"]))}
    posterior_by_row: dict[int, np.ndarray] = {}
    uniform = np.full((3, 3), 1 / 9, dtype=np.float64)
    records: list[dict] = []
    identity: dict[int, int] = {}
    order = sorted(range(len(data["step_index"])), key=lambda i: (int(data["episode_seed"][i]), int(data["step_index"][i])))
    for i in order:
        target = data["utility_target"][i]
        oracle_action = int(np.argmax(target))
        hypothesis_utility = data["mode_utilities"][:, i].transpose(0, 2, 1).reshape(9, 8)
        hypothesis_selected = np.argmax(hypothesis_utility, axis=1)
        hypothesis_regret = target[oracle_action] - target[hypothesis_selected]
        best_action_hypothesis = int(np.argmin(hypothesis_regret))
        identity[i] = int(np.argmin(np.mean(np.abs(hypothesis_utility - target[None]), axis=1)))
        step = int(data["step_index"][i])
        if step == 0:
            posterior = uniform.copy()
        else:
            previous = lookup[(int(data["episode_seed"][i]), step - 1)]
            prior = persistence * posterior_by_row[previous] + (1 - persistence) * uniform
            differences = np.max(np.abs(data["candidate_actions"][previous] - data["previous_action"][i][None]), axis=1)
            executed = int(np.argmin(differences))
            predicted = data["mode_successors"][:, previous, executed]
            observed = data["current_state"][i].reshape(-1)
            active = data["current_state_mask"][i]
            scale = data["member_residual_scale"][:, None, :]
            error = np.mean((((predicted - observed[None, None]) / scale)[:, :, active]) ** 2, axis=-1)
            log_posterior = np.log(np.maximum(prior, 1e-30)) - error / temperature
            log_posterior -= np.max(log_posterior)
            posterior = np.exp(log_posterior); posterior /= posterior.sum()
            weights = posterior[:, None, :] * data["mode_probabilities"][:, i]
            weights /= np.maximum(weights.sum(axis=(0, 2), keepdims=True), 1e-30)
            score = np.sum(weights * data["mode_utilities"][:, i], axis=(0, 2))
            selected = int(np.argmax(score))
            records.append({
                "prior_error": float(np.sum(prior * error)),
                "posterior_error": float(np.sum(posterior * error)),
                "entropy": entropy(posterior),
                "effective_hypotheses": float(np.exp(entropy(posterior))),
                "regret": float(target[oracle_action] - target[selected]),
                "transition_winner": int(np.argmin(error)),
                "best_action_hypothesis": best_action_hypothesis,
                "action_agreement": int(np.argmin(error)) == best_action_hypothesis,
                "identity_stable": identity.get(previous) == identity[i],
            })
        posterior_by_row[i] = posterior
    entropies = np.asarray([r["entropy"] for r in records]); regrets = np.asarray([r["regret"] for r in records]); edges = np.quantile(entropies, [0, .25, .5, .75, 1])
    quartiles = []
    for q in range(4):
        include = (entropies >= edges[q]) & (entropies <= edges[q + 1] if q == 3 else entropies < edges[q + 1])
        quartiles.append({"quartile": q + 1, "entropy_minimum": float(edges[q]), "entropy_maximum": float(edges[q + 1]), "count": int(include.sum()), "mean_regret": float(regrets[include].mean())})
    prior = np.asarray([r["prior_error"] for r in records]); posterior = np.asarray([r["posterior_error"] for r in records])
    return {
        "transition_count": len(records),
        "mean_prior_executed_successor_error": float(prior.mean()),
        "mean_posterior_executed_successor_error": float(posterior.mean()),
        "posterior_error_ratio": float(posterior.mean() / prior.mean()),
        "posterior_error_improvement_fraction": float(1 - posterior.mean() / prior.mean()),
        "mean_posterior_entropy": float(entropies.mean()),
        "mean_effective_hypothesis_count": float(np.mean([r["effective_hypotheses"] for r in records])),
        "entropy_quartile_regret": quartiles,
        "adjacent_oracle_hypothesis_identity_stability_rate": float(np.mean([r["identity_stable"] for r in records])),
        "transition_winner_best_action_hypothesis_agreement_rate": float(np.mean([r["action_agreement"] for r in records])),
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    source = root / "data/round734-latent-rollout-tensors"
    build = root / "build-round735-belief-alignment-diagnostic"; build.mkdir(exist_ok=True)
    freeze = json.loads((root / "build-round734-bayesian-filter/selection-freeze.json").read_text())
    calibration = json.loads((root / "build-round734-bayesian-filter/calibration-verification.json").read_text())
    roles = {role: diagnose(load(source / f"{role}.npz"), freeze["chosen_temperature"], freeze["chosen_persistence"]) for role in ("selection", "calibration")}
    predictive = all(value["posterior_error_improvement_fraction"] > 0 for value in roles.values())
    agreement = float(np.mean([value["transition_winner_best_action_hypothesis_agreement_rate"] for value in roles.values()]))
    interpretation = "predictive_but_not_decisional" if predictive and agreement < 0.5 else "hypotheses_not_identifiable" if not predictive else "belief_is_decision_relevant"
    result = {
        "schema": "worldmodel.round735.belief-alignment-diagnostic.v1", "round": 735,
        "status": "complete_pending_independent_verification", "interpretation": interpretation,
        "round734_calibration_evidence_id": calibration["evidence_id"], "round734_selection_freeze_id": freeze["freeze_id"],
        "preregistration_sha256": sha256(root / "specs/round735_belief_alignment_diagnostic_preregistration.json"),
        "role_artifact_sha256": {role: sha256(source / f"{role}.npz") for role in roles}, "roles": roles,
        "model_selection_performed": False, "percentage_credit": 0, "new_outer_collection_permission": "denied",
        "fresh_closed_loop_permission": "denied", "round684_seeds_opened": False, "hardware_dispatch_count": 0,
    }
    result["result_id"] = canonical_id(result)
    (build / "diagnostic-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
