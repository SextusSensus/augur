#!/usr/bin/env python3
"""Build zero-step optimizer/scheduler/RNG state without training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_optimizer_state import build_optimizer_state

parser = argparse.ArgumentParser()
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--recipe", type=Path, required=True)
parser.add_argument("--normalization", type=Path, required=True)
parser.add_argument("--sampler", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(build_optimizer_state(args.bundle, args.recipe, args.normalization, args.sampler, args.output), indent=2, sort_keys=True))
