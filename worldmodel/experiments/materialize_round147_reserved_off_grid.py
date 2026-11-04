"""Materialize the untouched Round 147 off-grid transition population."""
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

CONFIG = ROOT / "configs" / "round147_reserved_off_grid_transition_validation.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R144 = module("r144_materializer_round147", "materialize_round144_probe_space_anchor_source.py")
R135, R134, R114 = R144.R135, R144.R134, R144.R114


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def serializable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def write_payload(output, config, rows, acknowledgements):
    payload = {
        "schema_version": "worldmodel-round147-reserved-off-grid-population/1.0",
        "reserved_frictions": config["reserved_frictions"],
        "generator": "experiments/materialize_round147_reserved_off_grid.py",
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "round146_checkpoint_sha256": hashlib.sha256(resolve(config, "round146_checkpoint").read_bytes()).hexdigest(),
        "rows": rows,
        "initialization_acknowledgements": acknowledgements,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, default=serializable, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "programs": len(rows), "transitions": sum(len(row["transition_trace"]) for row in rows), "all_initializations_acknowledged": all(acknowledgements), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--parallel", action="store_true")
    parser.add_argument("--worker-iterations", type=int)
    parser.add_argument("--worker-cone", type=int)
    args = parser.parse_args()
    config = load(CONFIG)
    destination = args.output.resolve() if args.output else (CONFIG.parent / config["outputs"]["population"]).resolve()
    if args.parallel:
        chunks = []
        with tempfile.TemporaryDirectory(prefix="round147-", dir=ROOT / "data") as temporary:
            processes = []
            for iterations in config["solver_iterations"]:
                for cone in config["cone_friction"]:
                    chunk = Path(temporary) / f"i{iterations}-c{cone}.json"
                    command = [sys.executable, str(Path(__file__).resolve()), "--worker-iterations", str(iterations), "--worker-cone", str(cone), "--output", str(chunk)]
                    processes.append((iterations, cone, chunk, subprocess.Popen(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)))
            for iterations, cone, chunk, process in processes:
                stdout, stderr = process.communicate(timeout=3600)
                if process.returncode != 0:
                    raise RuntimeError(f"worker i{iterations}-c{cone} failed: {stderr}\n{stdout}")
                chunks.append(load(chunk))
                print(f"joined iterations={iterations} cone={cone} programs={len(chunks[-1]['rows'])}", flush=True)
        rows = [row for chunk in chunks for row in chunk["rows"]]
        acknowledgements = [value for chunk in chunks for value in chunk["initialization_acknowledgements"]]
        write_payload(destination, config, rows, acknowledgements)
        return 0
    c135_path = resolve(config, "round135_config")
    c135 = load(c135_path)
    c109 = load((c135_path.parent / c135["round109_config"]).resolve())
    c63 = load((c135_path.parent / c135["round63_config"]).resolve())
    suite = load(resolve(config, "round130_checkpoint"))["program_suite"]
    sequences, reflection_map = suite["sequences"], suite["reflection_map"]
    rows, acknowledgements = [], []
    for iterations in config["solver_iterations"]:
        if args.worker_iterations is not None and iterations != args.worker_iterations:
            continue
        for cone in config["cone_friction"]:
            if args.worker_cone is not None and cone != args.worker_cone:
                continue
            client = R134.SolverClient((c135_path.parent / c135["adapter"]).resolve(), iterations, cone)
            try:
                latents = {friction: R114.identify(client, c63, friction) for friction in config["reserved_frictions"]}
                for friction in config["reserved_frictions"]:
                    for gap in c109["surface_gaps_m"]:
                        for offset in c109["lateral_offsets_m"]:
                            contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
                            for velocity in config["lateral_velocities_m_s"]:
                                sign = 1 if velocity[1] > 0 else -1
                                signed_offset = offset if sign > 0 else -offset
                                for program in sorted(sequences):
                                    actions = sequences[program] if sign > 0 else sequences[reflection_map[program]]
                                    _, _, acknowledged, initialization, trace = R144.execute_with_trace(client, c135, c63, iterations, cone, friction, gap, signed_offset, velocity, actions)
                                    acknowledgements.append(acknowledged)
                                    rows.append({"role": "sealed_off_grid", "setting": f"i{iterations}-c{cone}", "iterations": iterations, "cone_friction": cone, "friction": friction, "program": program, "actions": actions, "gap": gap, "base_offset": offset, "offset": signed_offset, "velocity_sign": sign, "mechanism_fingerprint": latents[friction], "initialization_request": initialization, "transition_trace": trace})
            finally:
                client.close()
            print(f"completed iterations={iterations} cone={cone} programs={len(rows)}", flush=True)
    write_payload(destination, config, rows, acknowledgements)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
