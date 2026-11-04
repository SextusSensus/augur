#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON_ROOT = ROOT if (ROOT / "src").is_dir() else ROOT.parent / "share/worldmodel/python"
sys.path.insert(0, str(PYTHON_ROOT))
from src.external_xarm_source import verify_external_xarm_source

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predecessor", type=Path, default=ROOT / "data/round-662-ur5-semantic-trajectory-audit-evidence.json")
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round663_gate1_external_xarm_source_contract.json")
    parser.add_argument("--cache-root", type=Path, default=ROOT / "data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify_external_xarm_source(args.predecessor, args.contract, args.cache_root)
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
