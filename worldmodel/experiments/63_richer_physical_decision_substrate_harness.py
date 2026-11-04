"""Round 63 Gauntlet: richer matched physical decision substrate."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.decision_regime import from_dict as suite_from_dict
from src.mechanism_substrate import SubstrateClient, SubstrateParameters
from src.partial_forecast import artifact_sha256
from src.physical_decision_substrate import (
    DecisionAction, DecisionContext, DecisionOutcome, context_from_dict, deployable_input,
)
from src.task_objective import select, utility
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round63_richer_physical_decision_substrate.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config: dict, key: str) -> Path:
    return (CONFIG.parent / config[key]).resolve()


def contexts(config: dict) -> list[DecisionContext]:
    rows = []
    index = 0
    for role, key in (("calibration", "calibration_friction"), ("interpolation_test", "interpolation_friction")):
        for friction in config[key]:
            gap = config["surface_gaps_m"][index % len(config["surface_gaps_m"])]
            offset = config["lateral_offsets_m"][index % len(config["lateral_offsets_m"])]
            rows.append(DecisionContext(f"{role}-f{friction:.2f}-c{index:02d}", role, float(friction), float(gap), float(offset)))
            index += 1
    return rows


def actions(config: dict) -> list[DecisionAction]:
    return [DecisionAction(name, np.asarray(vector, dtype=float), config["duration_s"], config["maximum_speed_m_s"]) for name, vector in sorted(config["actions"].items())]


def simulate(config: dict) -> list[dict]:
    client = SubstrateClient(resolve(config, "simulator"))
    records = []
    try:
        for context in contexts(config):
            reset_digests = []
            for action in actions(config):
                parameters = SubstrateParameters(
                    context.context_id, object_mass_kg=config["object_mass_kg"],
                    object_side_m=config["object_side_m"], pusher_radius_m=config["pusher_radius_m"],
                    lateral_friction=context.friction,
                )
                contact_distance = config["object_side_m"] / 2 + config["pusher_radius_m"]
                robot = [-(contact_distance + context.surface_gap_m), context.lateral_offset_m]
                initialized = client.request({
                    "op": "init", "robot_position_m": robot, "object_position_m": [0.0, 0.0],
                    **parameters.payload(), "max_speed_m_s": config["maximum_speed_m_s"],
                    "workspace_half_extent_m": 2.0,
                })
                if initialized.get("protocol") != "worldmodel-mechanism-jsonl/1.0" or initialized.get("fixed_dt_s") != 1 / 240:
                    raise ContractValidationError("Round 63 simulator protocol differs")
                settle = client.request({"op": "step", "velocity_m_s": [0.0, 0.0], "duration_s": config["settle_duration_s"]})
                reset = {
                    "robot_position_m": settle["state"]["robot_position_m"],
                    "object_position_m": settle["state"]["object_position_m"],
                    "object_velocity_m_s": settle["state"]["object_linear_velocity_m_s"][:2],
                }
                reset_digest = hashlib.sha256(canonical_json(reset)).hexdigest()
                reset_digests.append(reset_digest)
                response = client.request({"op": "step", "velocity_m_s": action.velocity_m_s.tolist(), "duration_s": action.duration_s})
                outcome = DecisionOutcome(
                    np.asarray(reset["object_position_m"], dtype=float),
                    np.asarray(response["state"]["object_position_m"], dtype=float),
                    bool(response["contact"]["normal_impulse_n_s"] >= 1e-6),
                    float(response["contact"]["normal_impulse_n_s"]),
                    float(response["maximum_kinetic_energy_j"]),
                )
                records.append({
                    "context_id": context.context_id, "role": context.role, "friction": context.friction,
                    "surface_gap_m": context.surface_gap_m, "lateral_offset_m": context.lateral_offset_m,
                    "action": action.name, "action_vector_m_s": action.velocity_m_s.tolist(),
                    "duration_s": action.duration_s, "reset_sha256": reset_digest,
                    "initial_robot_position_m": reset["robot_position_m"],
                    "initial_object_position_m": reset["object_position_m"],
                    "initial_object_velocity_m_s": reset["object_velocity_m_s"],
                    "final_object_position_m": outcome.final_object_position_m.tolist(),
                    "displacement_x_m": outcome.displacement_x_m,
                    "force_contact": bool(outcome.force_contact),
                    "normal_impulse_n_s": outcome.normal_impulse_n_s,
                    "maximum_kinetic_energy_j": outcome.maximum_kinetic_energy_j,
                    "outcome_signature": list(outcome.signature()),
                })
            if len(set(reset_digests)) != 1:
                raise ContractValidationError("matched context reset differs")
    finally:
        client.close()
    return records


def core_compute() -> dict:
    config = load(CONFIG)
    suite_path = resolve(config, "round62_suite")
    evidence_path = resolve(config, "round62_evidence")
    suite_payload = load(suite_path)
    suite = suite_from_dict(suite_payload)
    records = simulate(config)
    decisions = []
    for context in contexts(config):
        rows = [row for row in records if row["context_id"] == context.context_id]
        for regime, objective in sorted(suite.regimes.items()):
            candidates = [{
                "action": row["action"],
                "utility": utility(
                    row["initial_object_position_m"][0], row["final_object_position_m"][0],
                    float(row["force_contact"]), row["normal_impulse_n_s"], row["action_vector_m_s"], objective,
                ),
            } for row in rows]
            chosen = select(candidates)
            ordered = sorted(candidates, key=lambda row: (-row["utility"], row["action"]))
            top = [row["action"] for row in candidates if abs(row["utility"] - ordered[0]["utility"]) <= 1e-12]
            decisions.append({
                "context_id": context.context_id, "role": context.role, "regime": regime,
                "selected_action": chosen, "oracle_top_actions": sorted(top),
                "unique_optimum": len(top) == 1,
                "top_margin": float(ordered[0]["utility"] - ordered[1]["utility"]),
                "candidates": candidates,
            })
    scopes = ("all", "calibration", "interpolation_test")
    counts = {scope: dict(Counter(row["selected_action"] for row in decisions if scope == "all" or row["role"] == scope)) for scope in scopes}
    totals = {scope: sum(scope == "all" or row["role"] == scope for row in decisions) for scope in scopes}
    signatures = {context.context_id: len({tuple(row["outcome_signature"]) for row in records if row["context_id"] == context.context_id}) for context in contexts(config)}
    diversity = {context.context_id: len({row["selected_action"] for row in decisions if row["context_id"] == context.context_id}) for context in contexts(config)}
    metrics = {
        "trials": len(records), "decisions": len(decisions), "actions_per_decision": len(actions(config)),
        "counts": counts, "distinct_actions": {scope: len(counts[scope]) for scope in scopes},
        "dominant_action_fraction": {scope: max(counts[scope].values()) / totals[scope] for scope in scopes},
        "outcome_signatures_per_context": signatures, "selected_actions_per_context": diversity,
        "unique_margin_fraction": float(np.mean([row["unique_optimum"] and row["top_margin"] >= config["minimum_unique_margin"] for row in decisions])),
        "minimum_margin": float(min(row["top_margin"] for row in decisions)),
        "finite_telemetry_and_utilities": all(np.isfinite(value) for row in records for value in (row["displacement_x_m"], row["normal_impulse_n_s"], row["maximum_kinetic_energy_j"]) ) and all(np.isfinite(candidate["utility"]) for row in decisions for candidate in row["candidates"]),
    }
    return {
        "lineage": {"round62_suite_sha256": sha(suite_path), "round62_evidence_sha256": sha(evidence_path), "simulator_sha256": sha(resolve(config, "simulator"))},
        "suite_identity": artifact_sha256(suite_payload), "records": records, "decisions": decisions,
        "metrics": metrics,
        "audit": {"model_prediction_reads": 0, "target_reads_for_oracle_audit": len(decisions) * len(actions(config)), "deployable_target_or_model_fields": 0},
    }


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest())
    return 0


def main() -> int:
    config = load(CONFIG)
    upstream = [resolve(config, key) for key in ("round62_suite", "round62_evidence", "simulator")]
    before = {str(path): sha(path) for path in upstream}
    core = core_compute()
    repeat = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip()
    after = {str(path): sha(path) for path in upstream}
    sample_context = {"context_id": "x", "role": "calibration", "friction": 0.5, "surface_gap_m": 0.01, "lateral_offset_m": 0.0}
    sample_input = {"robot_position_m": [-0.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [0.5, 0], "duration_s": 0.2}
    changed_suite = copy.deepcopy(load(resolve(config, "round62_suite")))
    changed_suite["regimes"]["progress_first"]["action_weight"] += 0.01
    negative = [
        expect("negative_gap", lambda: context_from_dict({**sample_context, "surface_gap_m": -0.01})),
        expect("unknown_context_field", lambda: context_from_dict({**sample_context, "target_dx_m": 1.0})),
        expect("excessive_speed", lambda: DecisionAction("bad", np.asarray([2.0, 0.0]), 0.2, 1.5)),
        expect("negative_duration", lambda: DecisionAction("bad", np.asarray([0.0, 0.0]), -0.2, 1.5)),
        expect("negative_outcome", lambda: DecisionOutcome(np.zeros(2), np.zeros(2), False, -1.0, 0.0)),
        expect("target_injection", lambda: deployable_input({**sample_input, "target_position_m": [1, 0]})),
        expect("model_prediction_injection", lambda: deployable_input({**sample_input, "predicted_contact": 1})),
        expect("changed_suite", lambda: suite_from_dict(changed_suite) if artifact_sha256(changed_suite) == core["suite_identity"] else (_ for _ in ()).throw(ContractValidationError("suite identity differs"))),
    ]
    metrics = core["metrics"]
    expected_suite = sha(resolve(config, "round62_suite"))
    selected = set(metrics["counts"]["all"])
    low_medium = {"cautious_push", "steady_push"}
    high_oblique = {"fast_push", "left_arc", "right_arc"}
    gates = {
        "exact_lineage_protocol_contexts_actions_units": core["lineage"]["round62_suite_sha256"] == expected_suite and core["suite_identity"] == "d381a137aaf49cb042720c9f2c0e249774a06bf684b85eaa93b77c171abb836e" and len(contexts(config)) == 8 and len(actions(config)) == 7,
        "exact_matched_trials_decisions_no_model_reads": metrics["trials"] == 56 and metrics["decisions"] == 48 and metrics["actions_per_decision"] == 7 and core["audit"]["model_prediction_reads"] == 0 and all(len({row["reset_sha256"] for row in core["records"] if row["context_id"] == context.context_id}) == 1 for context in contexts(config)),
        "overall_and_role_action_diversity": all(metrics["distinct_actions"][scope] >= config["minimum_distinct_actions"] for scope in ("all", "calibration", "interpolation_test")),
        "dominance_control": all(value <= config["maximum_dominant_action_fraction"] for value in metrics["dominant_action_fraction"].values()),
        "within_context_regime_diversity": all(value >= 2 for value in metrics["selected_actions_per_context"].values()),
        "physical_outcome_diversity": all(value >= config["minimum_outcome_signatures_per_context"] for value in metrics["outcome_signatures_per_context"].values()),
        "unique_margin_and_finiteness": metrics["unique_margin_fraction"] >= config["minimum_margin_fraction"] and metrics["finite_telemetry_and_utilities"],
        "nonbinary_strategy_coverage": bool(selected & low_medium) and bool(selected & high_oblique),
        "strict_refusals": len(negative) == 8 and all(row["status"] == "pass" for row in negative),
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round63-evidence/1.0", "round": 63,
        "title": "Richer physical decision substrate", "passed": passed, "project_complete": False,
        "gates": gates, **core, "negative_cases": negative,
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": "decision-diverse physical oracle benchmark suitable for goal-conditioned model audit" if passed else "no richer decision-substrate acceptance; do not train goal-conditioned selector",
        "limits": ["simulator-oracle benchmark only", "no model selection, planning, policy, hardware, safety, or deployment authority"],
    }
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"records", "decisions"}}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
