#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_external_dataset_intake import build_intake

def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--authorization-package", type=Path, required=True); parser.add_argument("--authorization-request", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); result = build_intake(args.dataset, args.authorization_package, args.authorization_request, args.output); print(result["intake"]["intake_id"]); return 0
if __name__ == "__main__": raise SystemExit(main())
