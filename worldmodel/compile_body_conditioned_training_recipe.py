#!/usr/bin/env python3
"""Compile a future-training recipe from JSON without executing training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_training_recipe import compile_training_recipe

parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(compile_training_recipe(args.config, args.output), indent=2, sort_keys=True))
