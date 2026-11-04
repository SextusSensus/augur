#!/usr/bin/env python3
"""Build physics-aware train-only statistics without training."""
import argparse
import json
from pathlib import Path

from src.body_conditioned_train_normalization import build_train_normalization

parser = argparse.ArgumentParser()
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(build_train_normalization(args.bundle, args.output), indent=2, sort_keys=True))
