"""Materialize physical branches from recursively predicted source-fit states."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.regime_aware_equivariant_transition import from_dict

CONFIG = ROOT / "configs" / "round149_source_on_policy_state_intervention_acquisition.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R148 = module("r148_round149", "148_recursive_off_grid_rollout_audit_harness.py")
R135 = module("r135_round149", "135_solver_robust_uncertainty_harness.py")
R134, R114 = R135.R134, R135.R114


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def role_lookup(manifest):
    return {(group["iterations"], group["cone_friction"], group["friction"]): group["role"] for group in manifest["groups"]}


def build_specs(config):
    population = load(resolve(config, "round144_population"))
    roles = role_lookup(load(resolve(config, "round145_manifest")))
    rows = []
    for row in population["rows"]:
        if roles[(row["iterations"], row["cone_friction"], row["friction"])] == "fit":
            item = row
            item["mechanism_fingerprint"] = row["inference_features"][9:25]
            rows.append(item)
    model = from_dict(load(resolve(config, "round146_checkpoint"))["model"])
    recursive = R148.recursive_rollout(model, rows)
    specs = []
    for index, row in enumerate(rows):
        for step_index in config["branch_steps"]:
            previous = recursive[step_index - 1]
            previous_cumulative = recursive[step_index - 2]["cumulative_impulse"][index] if step_index > 1 else 0.0
            prior_impulse = float(previous["cumulative_impulse"][index] - previous_cumulative)
            initialization = dict(row["initialization_request"])
            initialization["robot_position_m"] = previous["robot"][index].tolist()
            initialization["object_position_m"] = previous["object_position"][index].tolist()
            initialization["object_velocity_m_s"] = previous["velocity"][index].tolist()
            step = row["transition_trace"][step_index]
            specs.append({
                "source_key": {"setting": row["setting"], "iterations": row["iterations"], "cone_friction": row["cone_friction"], "friction": row["friction"], "program": row["program"], "gap": row["gap"], "base_offset": row["base_offset"], "velocity_sign": row["velocity_sign"], "branch_step": step_index},
                "mechanism_fingerprint": row["mechanism_fingerprint"],
                "predicted_causal_history": {"prior_contact": bool(previous["contact"][index]), "prior_impulse_n_s": prior_impulse, "program_phase": step_index / 9.0},
                "initialization_request": initialization,
                "action": step["action"],
                "action_vector_m_s": step["action_vector_m_s"],
                "duration_s": step["duration_s"],
            })
    return specs


def worker(config, spec_path, output_path):
    specs = load(spec_path)
    if not specs:
        raise RuntimeError("intervention worker is empty")
    first = specs[0]["source_key"]
    iterations, cone = first["iterations"], first["cone_friction"]
    client = R134.SolverClient(resolve(config, "adapter"), iterations, cone)
    rows = []
    expected_solver = {"num_solver_iterations": iterations, "enable_cone_friction": cone, "deterministic_overlapping_pairs": 1, "fixed_time_step_s": 1 / 240}
    try:
        for spec in specs:
            request = spec["initialization_request"]
            acknowledgement = client.request(request)
            acknowledged = acknowledgement.get("initialized_robot_position_m") == request["robot_position_m"] and acknowledgement.get("initialized_object_position_m") == request["object_position_m"] and acknowledgement.get("initialized_object_velocity_m_s") == request["object_velocity_m_s"] and acknowledgement.get("prebranch_physics_substeps") == 0 and acknowledgement.get("solver_configuration") == expected_solver
            result = client.request({"op": "step", "velocity_m_s": spec["action_vector_m_s"], "duration_s": spec["duration_s"]})
            post = R114.state(result)
            rows.append({**spec, "initialization_acknowledged": acknowledged, "realized_transition": {"post_state": {key: post[key] for key in ("robot_position_m", "object_position_m", "object_velocity_m_s")}, "contact_occurred": bool(result["contact"]["occurred"]), "contact_substeps": int(result["contact"]["contact_substeps"]), "normal_impulse_n_s": float(result["contact"]["normal_impulse_n_s"])}})
    finally:
        client.close()
    output_path.write_text(json.dumps({"rows": rows}, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker-spec", type=Path)
    parser.add_argument("--worker-output", type=Path)
    args = parser.parse_args()
    config = load(CONFIG)
    if args.worker_spec:
        worker(config, args.worker_spec.resolve(), args.worker_output.resolve())
        return 0
    destination = args.output.resolve() if args.output else (CONFIG.parent / config["outputs"]["population"]).resolve()
    specs = build_specs(config)
    grouped = {}
    for spec in specs:
        key = (spec["source_key"]["iterations"], spec["source_key"]["cone_friction"])
        grouped.setdefault(key, []).append(spec)
    chunks = []
    with tempfile.TemporaryDirectory(prefix="round149-", dir=ROOT / "data") as temporary:
        temporary = Path(temporary)
        processes = []
        for (iterations, cone), values in sorted(grouped.items()):
            spec_path, result_path = temporary / f"i{iterations}-c{cone}-spec.json", temporary / f"i{iterations}-c{cone}-result.json"
            spec_path.write_text(json.dumps(values, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
            command = [sys.executable, str(Path(__file__).resolve()), "--worker-spec", str(spec_path), "--worker-output", str(result_path)]
            processes.append((iterations, cone, result_path, subprocess.Popen(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)))
        for iterations, cone, result_path, process in processes:
            stdout, stderr = process.communicate(timeout=3600)
            if process.returncode != 0:
                raise RuntimeError(f"worker i{iterations}-c{cone} failed: {stderr}\n{stdout}")
            rows = load(result_path)["rows"]
            chunks.append(rows)
            print(f"joined iterations={iterations} cone={cone} interventions={len(rows)}", flush=True)
    records = [row for chunk in chunks for row in chunk]
    payload = {"schema_version": "worldmodel-round149-source-on-policy-interventions/1.0", "generator": "experiments/materialize_round149_source_on_policy_interventions.py", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "source_programs": config["expected_source_programs"], "branch_steps": config["branch_steps"], "reserved_future_frictions": config["reserved_future_frictions"], "rows": records}
    destination.write_text(json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "interventions": len(records), "acknowledged": sum(row["initialization_acknowledged"] for row in records), "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
