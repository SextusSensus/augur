"""Round 27 Gauntlet for a mechanism-valid structured physics substrate."""

from __future__ import annotations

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
from src.mechanism_substrate import (
    SubstrateClient, SubstrateParameters, regimes, run_trial, trial_metrics,
    validate_trace,
)
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round27_mechanism_substrate.json"
ROUND26_EVIDENCE = ROOT / "data" / "round-26-latent-mechanism-reasoning.json"


def config() -> dict[str, Any]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def bootstrap_interval(values: np.ndarray, *, seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    means = np.empty(2000, dtype=np.float64)
    for index in range(len(means)):
        means[index] = np.mean(values[rng.integers(0, len(values), size=len(values))])
    return {
        "mean": float(np.mean(values)),
        "bootstrap_95_low": float(np.quantile(means, 0.025)),
        "bootstrap_95_high": float(np.quantile(means, 0.975)),
    }


def generate() -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    cfg = config(); definitions = regimes()
    simulator = (CONFIG.parent / cfg["simulator"]).resolve()
    trials: dict[str, list[dict[str, Any]]] = {name: [] for name in definitions}
    init_contract = None
    client = SubstrateClient(simulator)
    try:
        for seed_offset in range(cfg["seeds"]):
            seed = cfg["seed_base"] + seed_offset
            for name, parameters in definitions.items():
                trial, initialized = run_trial(
                    client, seed=seed, parameters=parameters,
                    trial_id=f"{name}-{seed_offset:04d}",
                )
                validate_trace(trial)
                if init_contract is None:
                    init_contract = initialized
                trials[name].append({
                    "trial_id": trial.trial_id, "seed": seed,
                    "initial_robot_position_m": list(trial.initial_robot_position_m),
                    "initial_object_position_m": list(trial.initial_object_position_m),
                    "phases": list(trial.phases), "metrics": trial_metrics(trial),
                })
    finally:
        client.close()
    payload = {"schema_version": "worldmodel-round27-traces/1.0", "regimes": trials}
    return trials, {
        "schema_version": payload["schema_version"],
        "sha256": hashlib.sha256(canonical_json(payload)).hexdigest(),
        "regimes": len(trials), "trials_per_regime": cfg["seeds"],
        "total_trials": sum(len(value) for value in trials.values()),
        "initialization_contract": init_contract,
    }


def column(trials: dict[str, list[dict[str, Any]]], regime: str, metric: str) -> np.ndarray:
    return np.asarray([item["metrics"][metric] for item in trials[regime]], dtype=np.float64)


def compute_core() -> dict[str, Any]:
    cfg = config(); trials, dataset = generate()
    contrasts = {
        "mass": ("mass_low", "mass_high"),
        "friction": ("friction_low", "friction_high"),
        "compliance": ("compliance_low", "compliance_high"),
        "damping": ("damping_low", "damping_high"),
        "geometry": ("geometry_small", "geometry_large"),
        "latency": ("latency_low", "latency_high"),
        "gain": ("gain_low", "gain_high"),
    }
    paired = {}
    for index, (mechanism, (low, high)) in enumerate(contrasts.items()):
        low_positions = np.asarray([item["metrics"]["final_object_position_m"] for item in trials[low]])
        high_positions = np.asarray([item["metrics"]["final_object_position_m"] for item in trials[high]])
        effects = np.linalg.norm(high_positions - low_positions, axis=1)
        paired[mechanism] = {
            "low_regime": low, "high_regime": high,
            "endpoint_effect_m": bootstrap_interval(effects, seed=cfg["seed_base"] + index),
            "maximum_endpoint_effect_m": float(np.max(effects)),
            "fraction_above_threshold": float(np.mean(effects > cfg["paired_effect_threshold_m"])),
        }
    summaries = {}
    scalar_metrics = (
        "pulse_object_speed_m_s", "terminal_object_speed_m_s", "coast_displacement_m",
        "peak_normal_force_n", "normal_impulse_n_s", "maximum_penetration_m",
        "maximum_kinetic_energy_j", "pulse_realized_robot_displacement_m",
    )
    for regime in trials:
        summaries[regime] = {
            metric: bootstrap_interval(column(trials, regime, metric), seed=cfg["seed_base"] + sum(map(ord, regime + metric)))
            for metric in scalar_metrics
        }
        onset = [item["metrics"]["first_contact_physics_step"] for item in trials[regime]]
        summaries[regime]["contact_onset"] = {
            "trials_with_contact": sum(value is not None for value in onset),
            "mean_physics_step": float(np.mean([value for value in onset if value is not None])) if any(value is not None for value in onset) else None,
        }
    trace_audit = {
        "nonfinite_or_negative_physics_values": 0,
        "workspace_escapes": 0,
        "energy_explosions": sum(
            item["metrics"]["maximum_kinetic_energy_j"] > cfg["maximum_energy_j"]
            for group in trials.values() for item in group
        ),
        "pulse_trials": len(trials) * cfg["seeds"],
        "positive_impulse_pulse_trials": sum(
            next(phase for phase in item["phases"] if phase["phase"] == "pulse")["contact"]["normal_impulse_n_s"] > 0
            for group in trials.values() for item in group
        ),
        "noncontact_force_violations": sum(
            (not phase["contact"]["occurred"]) and (
                phase["contact"]["peak_normal_force_n"] != 0 or phase["contact"]["normal_impulse_n_s"] != 0
            )
            for group in trials.values() for item in group for phase in item["phases"]
        ),
    }
    return {
        "dataset": dataset, "contrasts": paired, "regime_summaries": summaries,
        "trace_audit": trace_audit,
        "accepted_for_future_training": [],
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, OverflowError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def invalid_init(**overrides: Any) -> dict[str, Any]:
    payload = {
        "op": "init", "robot_position_m": [-0.25, 0.0], "object_position_m": [0.0, 0.0],
        **SubstrateParameters("invalid").payload(), "max_speed_m_s": 1.5,
        "workspace_half_extent_m": 2.0,
    }
    payload.update(overrides); return payload


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest()); return 0


def main() -> int:
    cfg = config(); before = hashlib.sha256(ROUND26_EVIDENCE.read_bytes()).hexdigest()
    core = compute_core(); repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=300,
    ).stdout.strip()
    simulator = (CONFIG.parent / cfg["simulator"]).resolve()
    client = SubstrateClient(simulator)
    try:
        negative_cases = [
            expect_refusal("step_before_init", lambda: client.request({"op": "step", "velocity_m_s": [0, 0], "duration_s": 0.1})),
            expect_refusal("missing_field", lambda: client.request({key: value for key, value in invalid_init().items() if key != "object_mass_kg"})),
            expect_refusal("zero_mass", lambda: client.request(invalid_init(object_mass_kg=0))),
            expect_refusal("zero_size", lambda: client.request(invalid_init(object_side_m=0))),
            expect_refusal("invalid_friction", lambda: client.request(invalid_init(lateral_friction=-1))),
            expect_refusal("invalid_restitution", lambda: client.request(invalid_init(restitution=2))),
            expect_refusal("invalid_linear_damping", lambda: client.request(invalid_init(linear_damping=2))),
            expect_refusal("invalid_stiffness", lambda: client.request(invalid_init(contact_stiffness_n_m=0))),
            expect_refusal("invalid_contact_damping", lambda: client.request(invalid_init(contact_damping_n_s_m=-1))),
            expect_refusal("invalid_latency", lambda: client.request(invalid_init(command_latency_substeps=1.5))),
            expect_refusal("invalid_gain", lambda: client.request(invalid_init(actuator_gain=0))),
            expect_refusal("nonfinite_position", lambda: client.request(invalid_init(robot_position_m=[float("nan"), 0]))),
            expect_refusal("malformed_json", lambda: client.raw_line("{not-json")),
            expect_refusal("unknown_operation", lambda: client.request({"op": "invent"})),
        ]
        client.request(invalid_init())
        negative_cases.extend((
            expect_refusal("nonfinite_command", lambda: client.request({"op": "step", "velocity_m_s": [float("nan"), 0], "duration_s": 0.1})),
            expect_refusal("excessive_speed", lambda: client.request({"op": "step", "velocity_m_s": [2.0, 0], "duration_s": 0.1})),
            expect_refusal("invalid_duration", lambda: client.request({"op": "step", "velocity_m_s": [0.1, 0], "duration_s": 0.101})),
        ))
    finally:
        client.close()
    after = hashlib.sha256(ROUND26_EVIDENCE.read_bytes()).hexdigest()

    s = core["regime_summaries"]; c = core["contrasts"]; audit = core["trace_audit"]
    mechanism_effects = {name: row["fraction_above_threshold"] >= cfg["minimum_effect_fraction"] for name, row in c.items()}
    directional = {
        "mass": s["mass_high"]["pulse_object_speed_m_s"]["mean"] < s["mass_low"]["pulse_object_speed_m_s"]["mean"],
        "friction_coast": s["friction_high"]["coast_displacement_m"]["mean"] < s["friction_low"]["coast_displacement_m"]["mean"],
        "friction_terminal": s["friction_high"]["terminal_object_speed_m_s"]["mean"] < s["friction_low"]["terminal_object_speed_m_s"]["mean"],
        "compliance_force": s["compliance_low"]["peak_normal_force_n"]["mean"] < s["compliance_high"]["peak_normal_force_n"]["mean"],
        "compliance_penetration": s["compliance_low"]["maximum_penetration_m"]["mean"] > s["compliance_high"]["maximum_penetration_m"]["mean"],
        "damping": s["damping_high"]["terminal_object_speed_m_s"]["mean"] < s["damping_low"]["terminal_object_speed_m_s"]["mean"],
        "latency": s["latency_high"]["pulse_realized_robot_displacement_m"]["mean"] < s["latency_low"]["pulse_realized_robot_displacement_m"]["mean"],
        "gain": s["gain_high"]["pulse_realized_robot_displacement_m"]["mean"] > s["gain_low"]["pulse_realized_robot_displacement_m"]["mean"],
        "geometry": s["geometry_large"]["contact_onset"]["mean_physics_step"] <= s["geometry_small"]["contact_onset"]["mean_physics_step"],
    }
    init = core["dataset"]["initialization_contract"]
    gates = {
        "observable_exact_physics_contract": init["protocol"] == "worldmodel-mechanism-jsonl/1.0" and init["fixed_dt_s"] == 1/240 and init["gravity_m_s2"] == -9.81 and init["support_plane"] and init["persistent_object_velocity"],
        "finite_bounded_complete_traces": core["dataset"]["total_trials"] == 450 and audit["nonfinite_or_negative_physics_values"] == audit["workspace_escapes"] == audit["energy_explosions"] == 0,
        "all_mechanisms_measurably_expressed": all(mechanism_effects.values()),
        "mass_direction": directional["mass"],
        "friction_direction": directional["friction_coast"] and directional["friction_terminal"],
        "compliance_direction": directional["compliance_force"] and directional["compliance_penetration"],
        "damping_geometry_latency_gain_directions": all(directional[key] for key in ("damping", "latency", "gain", "geometry")),
        "contact_force_impulse_consistency": audit["noncontact_force_violations"] == 0 and audit["positive_impulse_pulse_trials"] / audit["pulse_trials"] >= 0.95,
        "negative_cases": len(negative_cases) == 17 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round26_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }
    direction_by_mechanism = {
        "mass": directional["mass"],
        "friction": directional["friction_coast"] and directional["friction_terminal"],
        "compliance": directional["compliance_force"] and directional["compliance_penetration"],
        "damping": directional["damping"],
        "geometry": directional["geometry"],
        "latency": directional["latency"],
        "gain": directional["gain"],
    }
    accepted = [
        name for name in mechanism_effects
        if mechanism_effects[name] and direction_by_mechanism[name]
    ]
    evidence = {
        "schema_version": "worldmodel-round27-evidence/1.0", "round": 27,
        "title": "Mechanism-valid physics substrate audit", "passed": all(gates.values()),
        "project_complete": False, "gates": gates, "mechanism_effect_gates": mechanism_effects,
        "directional_checks": directional, **core,
        "accepted_for_future_training": accepted,
        "negative_cases": negative_cases,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round26_evidence_unchanged": before == after},
        "accepted_claim": "controlled structured simulation substrate for preregistered mechanism-identification research" if all(gates.values()) else "no complete substrate claim; only individually passing mechanisms may be reconsidered after a new audit",
        "limits": ["PyBullet simulation only", "no learned model", "no real-world accuracy or sim-to-real claim", "no robot or safety qualification"],
    }
    output = (CONFIG.parent / cfg["outputs"]["evidence"]).resolve(); output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())
