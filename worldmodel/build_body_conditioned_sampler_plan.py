#!/usr/bin/env python3
"""Build a version-stable future-training receipt order without training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_deterministic_sampler import build_sampler_plan

parser = argparse.ArgumentParser()
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--recipe", type=Path, required=True)
parser.add_argument("--epochs", type=int, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(build_sampler_plan(args.bundle, args.recipe, args.epochs, args.output), indent=2, sort_keys=True))
