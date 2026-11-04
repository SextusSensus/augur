#!/usr/bin/env python3
"""Build an atomic initialized resume checkpoint without training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_resume_checkpoint import build_initial_resume_checkpoint

parser = argparse.ArgumentParser()
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--recipe", type=Path, required=True)
parser.add_argument("--normalization", type=Path, required=True)
parser.add_argument("--sampler", type=Path, required=True)
parser.add_argument("--optimizer-state", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(build_initial_resume_checkpoint(args.bundle, args.recipe, args.normalization, args.sampler, args.optimizer_state, args.output), indent=2, sort_keys=True))
