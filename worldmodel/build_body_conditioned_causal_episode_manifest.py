#!/usr/bin/env python3
"""Build a validated Round 638 causal episode manifest package."""
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_causal_episode_manifest import build_causal_episode_manifest

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = build_causal_episode_manifest(args.source, args.output)
    print(result["summary"]["manifest_identity"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
