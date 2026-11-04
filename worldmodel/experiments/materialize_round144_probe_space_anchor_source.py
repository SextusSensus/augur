"""Materialize Round 144 cone-specific anchor source rollouts with step traces."""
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

from src.closed_reflection_equivariant_rollout import rollout
from src.observable_risk_uncertainty import observable_features
from src.reflection_equivariant_transition import from_dict as point_from_dict

CONFIG = ROOT / "configs" / "round144_probe_space_anchor_source_acquisition.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R135 = module("r135_round144", "135_solver_robust_uncertainty_harness.py")
R134, R114 = R135.R134, R135.R114


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def vector(boundary):
    return np.asarray([*boundary.displacement_m, *boundary.velocity_m_s, boundary.cumulative_impulse_n_s], dtype=float)


def serializable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def compact_state(result):
    state = R114.state(result)
    return {
        "robot_position_m": state["robot_position_m"],
        "object_position_m": state["object_position_m"],
        "object_velocity_m_s": state["object_velocity_m_s"],
    }


def execute_with_trace(client, c135, c63, iterations, cone, friction, gap, offset, velocity, actions):
    mechanism = R114.params(c63, friction)
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + gap), offset]
    request = R114.init_request(c63, mechanism, robot, velocity)
    acknowledgement = client.request(request)
    expected = {"num_solver_iterations": iterations, "enable_cone_friction": cone, "deterministic_overlapping_pairs": 1, "fixed_time_step_s": 1 / 240}
    acknowledged = acknowledgement.get("initialized_object_velocity_m_s") == velocity and acknowledgement.get("prebranch_physics_substeps") == 0 and acknowledgement.get("solver_configuration") == expected
    previous = {"robot_position_m": robot, "object_position_m": [0.0, 0.0], "object_velocity_m_s": velocity}
    trace, impulse, contact_substeps = [], 0.0, 0
    for index, action in enumerate(actions):
        action_vector = c63["actions"][action]
        result = client.request({"op": "step", "velocity_m_s": action_vector, "duration_s": c63["duration_s"]})
        current = compact_state(result)
        step_impulse = float(result["contact"]["normal_impulse_n_s"])
        step_substeps = int(result["contact"]["contact_substeps"])
        trace.append({
            "step": index,
            "action": action,
            "action_vector_m_s": action_vector,
            "duration_s": c63["duration_s"],
            "pre_state": previous,
            "post_state": current,
            "contact_occurred": bool(result["contact"]["occurred"]),
            "contact_substeps": step_substeps,
            "normal_impulse_n_s": step_impulse,
        })
        previous = current
        impulse += step_impulse
        contact_substeps += step_substeps
    target = np.asarray([*previous["object_position_m"], *previous["object_velocity_m_s"], impulse], dtype=float)
    return target, contact_substeps, acknowledged, request, trace


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--parallel", action="store_true")
    parser.add_argument("--worker-iterations", type=int)
    parser.add_argument("--worker-cone", type=int)
    args = parser.parse_args()
    config = load(CONFIG)
    output = args.output.resolve() if args.output else (CONFIG.parent / config["outputs"]["population"]).resolve()
    if args.parallel:
        chunks = []
        with tempfile.TemporaryDirectory(prefix="round144-", dir=ROOT / "data") as temporary:
            temporary = Path(temporary)
            processes = []
            for iterations in config["solver_iterations"]:
                for cone_text in sorted(config["cone_specific_anchors"]):
                    cone = int(cone_text)
                    chunk = temporary / f"i{iterations}-c{cone}.json"
                    command = [sys.executable, str(Path(__file__).resolve()), "--worker-iterations", str(iterations), "--worker-cone", str(cone), "--output", str(chunk)]
                    processes.append((iterations, cone, chunk, subprocess.Popen(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)))
            for iterations, cone, chunk, process in processes:
                stdout, stderr = process.communicate(timeout=3600)
                if process.returncode != 0:
                    raise RuntimeError(f"worker i{iterations}-c{cone} failed: {stderr}\n{stdout}")
                chunks.append(load(chunk))
                print(f"joined iterations={iterations} cone={cone} rows={len(chunks[-1]['rows'])}", flush=True)
        rows = [row for chunk in chunks for row in chunk["rows"]]
        acknowledgements = [value for chunk in chunks for value in chunk["initialization_acknowledgements"]]
        payload = dict(chunks[0])
        payload["rows"] = rows
        payload["initialization_acknowledgements"] = acknowledgements
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"output": str(output), "rows": len(rows), "all_initializations_acknowledged": all(acknowledgements), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, indent=2))
        return 0
    c135_path = resolve(config, "round135_config")
    c135 = load(c135_path)
    c109 = load((c135_path.parent / c135["round109_config"]).resolve())
    c63 = load((c135_path.parent / c135["round63_config"]).resolve())
    suite = load(resolve(config, "round130_checkpoint"))["program_suite"]
    sequences, reflection_map = suite["sequences"], suite["reflection_map"]
    point = point_from_dict(load(resolve(config, "round131_checkpoint"))["model"])
    action_order = sorted(c63["actions"])
    rows, acknowledgements = [], []
    for iterations in config["solver_iterations"]:
        if args.worker_iterations is not None and iterations != args.worker_iterations:
            continue
        for cone_text, anchors in sorted(config["cone_specific_anchors"].items()):
            cone = int(cone_text)
            if args.worker_cone is not None and cone != args.worker_cone:
                continue
            client = R134.SolverClient((c135_path.parent / c135["adapter"]).resolve(), iterations, cone)
            try:
                latents = {friction: R114.identify(client, c63, friction) for friction in anchors}
                for friction in anchors:
                    latent = latents[friction]
                    for gap in c109["surface_gaps_m"]:
                        for offset in c109["lateral_offsets_m"]:
                            contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
                            for velocity in config["lateral_velocities_m_s"]:
                                sign = 1 if velocity[1] > 0 else -1
                                signed_offset = offset if sign > 0 else -offset
                                relative = [-(contact + gap), signed_offset]
                                for program in sorted(sequences):
                                    actions = sequences[program] if sign > 0 else sequences[reflection_map[program]]
                                    target, contact_steps, acknowledged, initialization, trace = execute_with_trace(client, c135, c63, iterations, cone, friction, gap, signed_offset, velocity, actions)
                                    prediction = vector(rollout(point, actions, action_order, c63["actions"], relative, velocity, latent)[-1])
                                    features = observable_features(prediction, actions, c63["actions"], latent, relative)
                                    acknowledgements.append(acknowledged)
                                    rows.append({
                                        "role": "anchor_source_unassigned",
                                        "setting": f"i{iterations}-c{cone}",
                                        "iterations": iterations,
                                        "cone_friction": cone,
                                        "friction": friction,
                                        "program": program,
                                        "actions": actions,
                                        "gap": gap,
                                        "base_offset": offset,
                                        "offset": signed_offset,
                                        "velocity_sign": sign,
                                        "initialization_request": initialization,
                                        "transition_trace": trace,
                                        "target": target,
                                        "point": prediction,
                                        "inference_features": features,
                                        "contact_steps": int(contact_steps),
                                        "contact_regime": "contact" if contact_steps > 0 else "no_contact",
                                    })
            finally:
                client.close()
            print(f"completed iterations={iterations} cone={cone} rows={len(rows)}", flush=True)
    payload = {
        "schema_version": "worldmodel-round144-probe-space-anchor-source-population/1.0",
        "cone_specific_anchors": config["cone_specific_anchors"],
        "reserved_off_grid_frictions": config["reserved_off_grid_frictions"],
        "generator": "experiments/materialize_round144_probe_space_anchor_source.py",
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "point_model": point.to_dict(),
        "rows": rows,
        "initialization_acknowledgements": acknowledgements,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, default=serializable, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "rows": len(rows), "all_initializations_acknowledged": all(acknowledgements), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
