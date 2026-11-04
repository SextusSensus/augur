#!/usr/bin/env python3
"""Build a content-bound Round 641 training-execution authorization record."""
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_training_execution_authorization import build_authorization

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build_authorization(args.request, args.output)
    print(result["authorization"]["authorization_id"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
