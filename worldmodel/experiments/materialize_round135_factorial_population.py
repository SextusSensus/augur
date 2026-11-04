"""Materialize the immutable Round 135-138 solver/friction factorial population."""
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


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


R135 = module("r135_materializer", "135_solver_robust_uncertainty_harness.py")
OUTPUT = ROOT / "data" / "round-135-138-factorial-population-v0_1.json"


def serializable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def main():
    config, point, rows, acknowledgements = R135.generate()
    payload = {
        "schema_version": "worldmodel-round135-138-factorial-population/1.0",
        "generator": "experiments/135_solver_robust_uncertainty_harness.py",
        "generator_sha256": hashlib.sha256((ROOT / "experiments" / "135_solver_robust_uncertainty_harness.py").read_bytes()).hexdigest(),
        "source_config_schema": config["schema_version"],
        "point_model": point.to_dict(),
        "rows": rows,
        "initialization_acknowledgements": acknowledgements,
    }
    OUTPUT.write_text(json.dumps(payload, default=serializable, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "rows": len(rows), "all_initializations_acknowledged": all(acknowledgements), "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
