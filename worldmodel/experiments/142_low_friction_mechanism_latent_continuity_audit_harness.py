"""Round 142: dense low-friction mechanism fingerprint and probe continuity."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calibration_probe import fingerprint
from src.noninteraction_composed_uncertainty import from_dict as composed_from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round142_low_friction_mechanism_latent_continuity_audit.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R135 = module("r135_round142", "135_solver_robust_uncertainty_harness.py")
R134, R114, R95 = R135.R134, R135.R114, R135.R114.R95


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def transition(pre, result, velocity):
    post = R114.state(result)
    return {"pre_state": {key: pre[key] for key in ("robot_position_m", "object_position_m", "object_velocity_m_s")}, "post_state": {key: post[key] for key in ("robot_position_m", "object_position_m", "object_velocity_m_s")}, "action_vector_m_s": velocity, "force_contact": bool(result["contact"]["occurred"]), "normal_impulse_n_s": float(result["contact"]["normal_impulse_n_s"])}


def collect():
    config = load(CONFIG)
    c135_path = resolve(config, "round135_config")
    c135 = load(c135_path)
    c63 = load((c135_path.parent / c135["round63_config"]).resolve())
    rows = []
    for iterations in config["solver_iterations"]:
        for cone in config["cone_friction"]:
            client = R134.SolverClient((c135_path.parent / c135["adapter"]).resolve(), iterations, cone)
            try:
                for friction in config["frictions"]:
                    mechanism = R114.params(c63, friction)
                    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
                    robot = [-(contact + 0.01), 0.0]
                    acknowledgement = client.request(R114.init_request(c63, mechanism, robot, [0.0, 0.0]))
                    settled = client.request({"op": "step", "velocity_m_s": [0.0, 0.0], "duration_s": c63["settle_duration_s"]})
                    pre = R95.state(settled)
                    velocity = c63["actions"]["fast_push"]
                    result = client.request({"op": "step", "velocity_m_s": velocity, "duration_s": c63["duration_s"]})
                    probe = transition(pre, result, velocity)
                    latent = fingerprint([probe], c63["duration_s"])
                    p0 = np.asarray(probe["pre_state"]["object_position_m"], dtype=float)
                    p1 = np.asarray(probe["post_state"]["object_position_m"], dtype=float)
                    outcome = np.r_[p1 - p0, probe["post_state"]["object_velocity_m_s"], probe["normal_impulse_n_s"]]
                    expected = {"num_solver_iterations": iterations, "enable_cone_friction": cone, "deterministic_overlapping_pairs": 1, "fixed_time_step_s": 1 / 240}
                    rows.append({"setting": f"i{iterations}-c{cone}", "iterations": iterations, "cone_friction": cone, "friction": friction, "latent": latent.tolist(), "probe_outcome": outcome.tolist(), "probe_transition": probe, "solver_acknowledged": acknowledgement.get("solver_configuration") == expected and acknowledgement.get("prebranch_physics_substeps") == 0})
            finally:
                client.close()
    return rows


def support_distances(rows, config):
    model = composed_from_dict(load(resolve(config, "round141_checkpoint"))["model"]).uncertainty_model
    sealed = load(resolve(config, "round141_sealed_population"))["rows"]
    contexts = {}
    for setting in sorted({row["setting"] for row in sealed}):
        values = np.asarray([row["inference_features"] for row in sealed if row["setting"] == setting and row["friction"] == 0.18], dtype=float)
        contexts[setting] = values
    result = {}
    for row in rows:
        values = contexts[row["setting"]].copy()
        values[:, 9:25] = np.asarray(row["latent"], dtype=float)
        standardized = np.clip((values - model.mean) / model.scale, -8.0, 8.0)
        distance = np.sqrt(np.min(np.sum((standardized[:, None, :] - model.centers[None, :, :]) ** 2, axis=2), axis=1))
        result[(row["setting"], row["friction"])] = {"mean": float(distance.mean()), "maximum": float(distance.max())}
    return result


def analyze(rows):
    config = load(CONFIG)
    support = support_distances(rows, config)
    by_setting = {}
    adjacent_all = []
    for setting in sorted({row["setting"] for row in rows}):
        ordered = sorted((row for row in rows if row["setting"] == setting), key=lambda row: row["friction"])
        adjacent = []
        for left, right in zip(ordered, ordered[1:]):
            latent_jump = float(np.linalg.norm(np.asarray(right["latent"]) - np.asarray(left["latent"])))
            outcome_jump = float(np.linalg.norm(np.asarray(right["probe_outcome"]) - np.asarray(left["probe_outcome"])))
            item = {"left_friction": left["friction"], "right_friction": right["friction"], "latent_l2_jump": latent_jump, "probe_outcome_l2_jump": outcome_jump, "component_abs_jumps": np.abs(np.asarray(right["latent"]) - np.asarray(left["latent"])).tolist()}
            adjacent.append(item)
            adjacent_all.append({"setting": setting, **item})
        by_setting[setting] = {"adjacent": adjacent, "maximum_latent_jump": max(adjacent, key=lambda item: item["latent_l2_jump"]), "maximum_probe_jump": max(adjacent, key=lambda item: item["probe_outcome_l2_jump"]), "support": {str(row["friction"]): support[(setting, row["friction"])] for row in ordered}}
    iteration_latent_errors, iteration_outcome_errors = [], []
    lookup = {(row["iterations"], row["cone_friction"], row["friction"]): row for row in rows}
    for cone in config["cone_friction"]:
        for friction in config["frictions"]:
            reference = lookup[(50, cone, friction)]
            for iterations in (150, 300):
                other = lookup[(iterations, cone, friction)]
                iteration_latent_errors.append(np.asarray(other["latent"]) - np.asarray(reference["latent"]))
                iteration_outcome_errors.append(np.asarray(other["probe_outcome"]) - np.asarray(reference["probe_outcome"]))
    cone_latent = []
    cone_outcome = []
    for iterations in config["solver_iterations"]:
        for friction in config["frictions"]:
            off, on = lookup[(iterations, 0, friction)], lookup[(iterations, 1, friction)]
            cone_latent.append({"iterations": iterations, "friction": friction, "latent_l2": float(np.linalg.norm(np.asarray(off["latent"]) - np.asarray(on["latent"])))})
            cone_outcome.append({"iterations": iterations, "friction": friction, "outcome_l2": float(np.linalg.norm(np.asarray(off["probe_outcome"]) - np.asarray(on["probe_outcome"])))})
    return {"by_setting": by_setting, "global_maximum_latent_jump": max(adjacent_all, key=lambda item: item["latent_l2_jump"]), "global_maximum_probe_jump": max(adjacent_all, key=lambda item: item["probe_outcome_l2_jump"]), "maximum_iteration_latent_error": float(np.max(np.abs(iteration_latent_errors))), "maximum_iteration_probe_error": float(np.max(np.abs(iteration_outcome_errors))), "cone_latent_distance": cone_latent, "cone_probe_distance": cone_outcome}


def child():
    rows = collect()
    print(json.dumps({"rows": rows, "sha256": hashlib.sha256(canonical_json(rows)).hexdigest()}, separators=(",", ":"), sort_keys=True))
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round141_evidence", "round141_checkpoint", "round141_sealed_population")
    before = {key: sha(resolve(config, key)) for key in immutable}
    runs = []
    for _ in range(config["fresh_process_repeats"]):
        output = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--collect"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip().splitlines()[-1]
        runs.append(json.loads(output))
    after = {key: sha(resolve(config, key)) for key in immutable}
    rows = runs[0]["rows"]
    analysis = analyze(rows)
    population = {"cases_per_process": len(rows), "processes": len(runs), "frictions": len({row["friction"] for row in rows}), "settings": len({row["setting"] for row in rows}), "solver_acknowledgements": int(sum(row["solver_acknowledged"] for row in rows))}
    gates = {"exact_lineage_immutable_inputs": sha(resolve(config, "round141_evidence")) == config["expected_round141_evidence_sha256"] and sha(resolve(config, "round141_checkpoint")) == config["expected_round141_checkpoint_sha256"] and sha(resolve(config, "round141_sealed_population")) == config["expected_round141_sealed_population_sha256"] and before == after, "complete_dense_factorial_grid": population == {"cases_per_process": 126, "processes": 2, "frictions": 21, "settings": 6, "solver_acknowledgements": 126}, "exact_fresh_process_repeatability": runs[0]["sha256"] == runs[1]["sha256"] and runs[0]["rows"] == runs[1]["rows"], "finite_dimensioned_latent_probe_records": all(len(row["latent"]) == 16 and len(row["probe_outcome"]) == 5 and np.isfinite(np.asarray(row["latent"] + row["probe_outcome"])).all() for row in rows), "exact_iteration_invariance": analysis["maximum_iteration_latent_error"] == analysis["maximum_iteration_probe_error"] == 0.0, "strict_diagnostic_no_training_control": before == after}
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round142-evidence/1.0", "round": 142, "title": "Low-friction mechanism-latent continuity audit", "passed": passed, "project_complete": False, "gates": gates, "lineage": {key: before[key] for key in immutable}, "population": population, "probe_cases": rows, "analysis": analysis, "reproducibility": {"process_sha256": [run["sha256"] for run in runs], "exact_match": runs[0]["sha256"] == runs[1]["sha256"], "upstream_unchanged": before == after}, "audit": {"training_target_reads": 0, "transfer_selection_reads": 0, "goal_reads": 0, "controller_executions": 0}, "accepted_claim": "dense low-friction mechanism-latent continuity diagnostic authority" if passed else "no dense latent-continuity diagnostic authority", "limits": ["one fast-push identification probe", "PyBullet solver family", "diagnostic only", "no trained repair or controller authority"]}
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--collect" in sys.argv else main())
