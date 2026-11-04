#!/usr/bin/env python3
"""Build an immutable future-training bundle without executing training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_execution_bundle import build_execution_bundle

parser = argparse.ArgumentParser()
parser.add_argument("--onboarding", type=Path, required=True)
parser.add_argument("--recipe", type=Path, required=True)
parser.add_argument("--binding", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(build_execution_bundle(args.onboarding, args.recipe, args.binding, args.output), indent=2, sort_keys=True))
