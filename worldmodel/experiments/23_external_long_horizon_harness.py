"""Round 23 Gauntlet for external action-conditioned autoregressive rollouts."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.lerobot_adapter import (
    VectorTransitions, load_pinned_transitions, source_from_config,
    validate_split_episode_ids,
)
from src.sequence_dynamics import (
    build_windows, model_pair_payload, persistence_rollout, rollout,
    rollout_metrics, select_models, teacher_forced_rollout,
    validate_rollout_input,
)
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round23_external_long_horizon.json"
ROUND19_CONFIG = ROOT / "configs" / "round19_independent_structured_data.json"
ROUND19_HARNESS = ROOT / "experiments" / "19_independent_structured_data_harness.py"
ROUND19_EVIDENCE = ROOT / "data" / "round-19-independent-structured-data.json"


def load() -> tuple[dict[str, Any], VectorTransitions, dict[str, Any]]:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    source_config = json.loads(ROUND19_CONFIG.read_text(encoding="utf-8"))
    source = source_from_config(source_config["source"])
    cache = (ROUND19_CONFIG.parent / source_config["cache_path"]).resolve()
    transitions, report = load_pinned_transitions(source, cache)
    return config, transitions, report


def continuity_error(transitions: VectorTransitions) -> float:
    maximum = 0.0
    for episode in np.unique(transitions.episode):
        indices = np.flatnonzero(transitions.episode == episode)
        order = indices[np.argsort(transitions.frame[indices])]
        if len(order) > 1:
            maximum = max(maximum, float(np.max(np.abs(transitions.next_agent[order[:-1]] - transitions.agent[order[1:]]))))
    return maximum


def compute_core() -> dict[str, Any]:
    config, transitions, report = load()
    train, validation, test = (transitions.subset(name) for name in ("train", "validation", "test"))
    candidates = config["ridge_candidates"]
    conditioned_environment, conditioned_agent, conditioned_trace = select_models(
        train, validation, use_action=True, ridge_candidates=candidates,
        selection_horizon=config["selection_horizon"],
    )
    ablated_environment, ablated_agent, ablated_trace = select_models(
        train, validation, use_action=False, ridge_candidates=candidates,
        selection_horizon=config["selection_horizon"],
    )
    results: dict[str, Any] = {}
    audits = []
    for horizon in config["horizons"]:
        batch = build_windows(test, horizon)
        conditioned_agent_prediction, conditioned_environment_prediction, audit = rollout(
            batch.input_only(), horizon, conditioned_environment, conditioned_agent
        )
        ablated_agent_prediction, ablated_environment_prediction, _ = rollout(
            batch.input_only(), horizon, ablated_environment, ablated_agent
        )
        persistence_agent, persistence_environment = persistence_rollout(batch)
        teacher_agent, teacher_environment, teacher_audit = teacher_forced_rollout(
            batch, conditioned_environment, conditioned_agent
        )
        audits.append({"horizon": horizon, **audit})
        results[str(horizon)] = {
            "action_conditioned": rollout_metrics(batch, conditioned_agent_prediction, conditioned_environment_prediction),
            "action_ablated": rollout_metrics(batch, ablated_agent_prediction, ablated_environment_prediction),
            "persistence": rollout_metrics(batch, persistence_agent, persistence_environment),
            "teacher_forced_diagnostic": {
                **rollout_metrics(batch, teacher_agent, teacher_environment),
                "audit": teacher_audit,
            },
        }

    horizon = 4
    batch = build_windows(test, horizon)
    aligned_agent, aligned_environment, _ = rollout(batch.input_only(), horizon, conditioned_environment, conditioned_agent)
    aligned_metrics = rollout_metrics(batch, aligned_agent, aligned_environment)
    permutation = np.random.default_rng(config["shuffle_seed"]).permutation(len(batch.episode))
    shuffled_input = batch.input_only()
    shuffled_input["actions"] = shuffled_input["actions"][permutation]
    shuffled_agent, shuffled_environment, shuffle_audit = rollout(
        shuffled_input, horizon, conditioned_environment, conditioned_agent
    )
    shuffled_metrics = rollout_metrics(batch, shuffled_agent, shuffled_environment)
    shuffle_ratio = (
        shuffled_metrics["dynamic_environment_endpoint_rmse_native"]
        / aligned_metrics["dynamic_environment_endpoint_rmse_native"]
    )

    pair_count = config["counterfactual_pairs"]
    counterfactual_distinct = 0
    counterfactual_finite = 0
    action_separations = []
    endpoint_separations = []
    for index in range(pair_count):
        other = len(batch.episode) - 1 - index
        first_input = {
            "initial_agent": batch.true_agent[index:index + 1, 0],
            "initial_environment": batch.true_environment[index:index + 1, 0],
            "actions": batch.actions[index:index + 1],
        }
        second_input = {**first_input, "actions": batch.actions[other:other + 1]}
        _, first_environment, first_audit = rollout(first_input, horizon, conditioned_environment, conditioned_agent)
        _, second_environment, second_audit = rollout(second_input, horizon, conditioned_environment, conditioned_agent)
        action_distance = float(np.linalg.norm(first_input["actions"] - second_input["actions"]))
        endpoint_distance = float(np.linalg.norm(first_environment[:, -1] - second_environment[:, -1]))
        action_separations.append(action_distance); endpoint_separations.append(endpoint_distance)
        counterfactual_distinct += int(action_distance > 1e-6 and endpoint_distance > 1e-9)
        counterfactual_finite += int(np.isfinite(first_environment).all() and np.isfinite(second_environment).all() and first_audit["future_observation_reads"] == second_audit["future_observation_reads"] == 0)

    checkpoint = {
        "schema_version": "worldmodel-round23-checkpoint/1.0",
        "source_sha256": report["source_sha256"],
        "selection_horizon": config["selection_horizon"],
        "conditioned": model_pair_payload(conditioned_environment, conditioned_agent),
        "action_ablated": model_pair_payload(ablated_environment, ablated_agent),
    }
    return {
        "source": report,
        "next_agent_max_continuity_error": continuity_error(transitions),
        "models": checkpoint,
        "selection": {"conditioned": conditioned_trace, "action_ablated": ablated_trace},
        "horizons": results,
        "autoregressive_audits": audits,
        "shuffle": {"seed": config["shuffle_seed"], "metrics": shuffled_metrics, "ratio": shuffle_ratio, "audit": shuffle_audit},
        "counterfactual": {
            "pairs": pair_count, "distinct_finite_pairs": min(counterfactual_distinct, counterfactual_finite),
            "minimum_action_sequence_distance": min(action_separations),
            "minimum_predicted_endpoint_distance": min(endpoint_separations),
            "future_observation_reads": 0,
        },
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except (ContractValidationError, ValueError, IndexError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest())
    return 0


def main() -> int:
    config, transitions, report = load()
    before = hashlib.sha256(ROUND19_EVIDENCE.read_bytes()).hexdigest()
    core = compute_core()
    repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, timeout=180, check=True,
    ).stdout.strip()

    test = transitions.subset("test")
    bad_continuity = test.next_agent.copy(); bad_continuity[0, 0] += 1.0
    missing_next = np.empty((0, 2), dtype=np.float64)
    batch = build_windows(test, 4)
    valid_input = batch.input_only()
    negative_cases = [
        expect_refusal("corrupt_sequence_continuity", lambda: build_windows(dataclasses.replace(test, next_agent=bad_continuity), 4)),
        expect_refusal("split_leakage", lambda: validate_split_episode_ids({"train": [0, 1], "validation": [1], "test": [2]}, {0, 1, 2})),
        expect_refusal("missing_next_agent", lambda: build_windows(dataclasses.replace(test, next_agent=missing_next), 4)),
        expect_refusal("nonfinite_action", lambda: validate_rollout_input({**valid_input, "actions": np.full(valid_input["actions"].shape, np.nan)}, 4)),
        expect_refusal("mismatched_horizon", lambda: validate_rollout_input(valid_input, 8)),
        expect_refusal("future_observation_injection", lambda: validate_rollout_input({**valid_input, "future_environment": batch.true_environment[:, 1:]}, 4)),
    ]

    horizon_gates = {}
    for horizon in (1, 2, 4):
        row = core["horizons"][str(horizon)]
        conditioned, ablated, persistence = row["action_conditioned"], row["action_ablated"], row["persistence"]
        horizon_gates[str(horizon)] = {
            "environment_all": conditioned["environment_endpoint_rmse_native"] < min(ablated["environment_endpoint_rmse_native"], persistence["environment_endpoint_rmse_native"]),
            "environment_dynamic": conditioned["dynamic_environment_endpoint_rmse_native"] < min(ablated["dynamic_environment_endpoint_rmse_native"], persistence["dynamic_environment_endpoint_rmse_native"]),
            "agent": conditioned["agent_endpoint_rmse_native"] < min(ablated["agent_endpoint_rmse_native"], persistence["agent_endpoint_rmse_native"]),
        }
    horizon8 = core["horizons"]["8"]
    horizon8_values = [value for model in horizon8.values() if isinstance(model, dict) for key, value in model.items() if isinstance(value, (int, float)) and "rmse" in key]

    subprocess.run([sys.executable, str(ROUND19_HARNESS)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=120)
    after = hashlib.sha256(ROUND19_EVIDENCE.read_bytes()).hexdigest()
    gates = {
        "source_and_split_identity": (
            core["source"]["source_sha256"] == report["source_sha256"]
            and core["source"]["split_episode_counts"] == {"train": 144, "validation": 31, "test": 31}
        ),
        "exact_next_agent_continuity": core["next_agent_max_continuity_error"] == 0.0,
        "no_future_observation_leakage": all(audit["future_observation_reads"] == 0 and not audit["target_state_available_to_rollout"] for audit in core["autoregressive_audits"]),
        "environment_useful_through_horizon4": all(value["environment_all"] and value["environment_dynamic"] for value in horizon_gates.values()),
        "agent_useful_through_horizon4": all(value["agent"] for value in horizon_gates.values()),
        "horizon8_finite_reported": len(horizon8_values) >= 12 and all(np.isfinite(value) for value in horizon8_values),
        "shuffled_action_degradation": core["shuffle"]["ratio"] >= config["minimum_shuffle_degradation_ratio"] and core["shuffle"]["audit"]["future_observation_reads"] == 0,
        "counterfactual_sensitivity": core["counterfactual"]["distinct_finite_pairs"] == config["counterfactual_pairs"] and core["counterfactual"]["future_observation_reads"] == 0,
        "negative_cases": len(negative_cases) == 6 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round19_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }

    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.write_bytes(canonical_json(core["models"]))
    evidence = {
        "schema_version": "worldmodel-round23-evidence/1.0",
        "round": 23,
        "title": "External long-horizon structured reasoning",
        "passed": all(gates.values()),
        "project_complete": False,
        "gates": gates,
        "horizon_gate_details": horizon_gates,
        **core,
        "negative_cases": negative_cases,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round19_evidence_unchanged": before == after},
        "accepted_claim": "bounded action-sequence-conditioned autoregressive structured prediction on one external simulated task",
        "limits": ["source-native non-SI coordinates", "recorded future actions, not autonomous planning", "one simulated task and embodiment", "no causal identification, real-world, or hardware claim"],
    }
    evidence_path = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())
