"""Materialize fresh Round 140 low-friction source-only simulator evidence."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.closed_reflection_equivariant_rollout import rollout
from src.observable_risk_uncertainty import observable_features
from src.reflection_equivariant_transition import from_dict as point_from_dict

CONFIG = ROOT / "configs" / "round140_low_friction_noninteraction_source_audit.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R135 = module("r135_round140", "135_solver_robust_uncertainty_harness.py")
R134 = R135.R134
R114 = R135.R114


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


def main():
    config = load(CONFIG)
    c135 = load(resolve(config, "round135_config"))
    c109 = load((resolve(config, "round135_config").parent / c135["round109_config"]).resolve())
    c63 = load((resolve(config, "round135_config").parent / c135["round63_config"]).resolve())
    suite = load(resolve(config, "round130_checkpoint"))["program_suite"]
    sequences = suite["sequences"]
    reflection_map = suite["reflection_map"]
    point = point_from_dict(load(resolve(config, "round131_checkpoint"))["model"])
    action_order = sorted(c63["actions"])
    rows, acknowledgements = [], []
    for iterations in config["solver_iterations"]:
        for cone in config["cone_friction"]:
            client = R134.SolverClient((resolve(config, "round135_config").parent / c135["adapter"]).resolve(), iterations, cone)
            try:
                latents = {friction: R114.identify(client, c63, friction) for friction in config["source_frictions"]}
                for friction in config["source_frictions"]:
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
                                    target, contact_steps, acknowledged = R135.execute(client, c135, c63, iterations, cone, friction, gap, signed_offset, velocity, actions)
                                    prediction = vector(rollout(point, actions, action_order, c63["actions"], relative, velocity, latent)[-1])
                                    features = observable_features(prediction, actions, c63["actions"], latent, relative)
                                    acknowledgements.append(acknowledged)
                                    rows.append({"role": "new_source", "setting": f"i{iterations}-c{cone}", "friction": friction, "program": program, "actions": actions, "gap": gap, "base_offset": offset, "offset": signed_offset, "velocity_sign": sign, "target": target, "point": prediction, "inference_features": features, "contact_steps": int(contact_steps), "contact_regime": "contact" if contact_steps > 0 else "no_contact"})
            finally:
                client.close()
    output = resolve(config, "new_population")
    payload = {"schema_version": "worldmodel-round140-low-friction-source-population/1.0", "source_frictions": config["source_frictions"], "generator": "experiments/materialize_round140_low_friction_source.py", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "round135_generator_sha256": hashlib.sha256((ROOT / "experiments" / "135_solver_robust_uncertainty_harness.py").read_bytes()).hexdigest(), "point_model": point.to_dict(), "rows": rows, "initialization_acknowledgements": acknowledgements}
    output.write_text(json.dumps(payload, default=serializable, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "rows": len(rows), "all_initializations_acknowledged": all(acknowledgements), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
