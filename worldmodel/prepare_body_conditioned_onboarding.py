#!/usr/bin/env python3
"""Prepare the full body-conditioned data pipeline from one JSON file; never train."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.body_conditioned_onboarding import prepare_onboarding_package


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true", required=True)
    args = parser.parse_args()
    print(json.dumps(prepare_onboarding_package(args.config, args.output), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
