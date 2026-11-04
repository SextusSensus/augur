#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.multibody_contact_candidate_witness import compile_multibody_contact_candidates


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate1", type=Path, required=True)
    parser.add_argument("--predecessor", type=Path, required=True)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--scene", type=Path, required=True)
    parser.add_argument("--query", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = compile_multibody_contact_candidates(args.gate1, args.predecessor, args.mesh, args.scene, args.query)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
