#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PYTHON_ROOT = ROOT if (ROOT / "src").is_dir() else ROOT.parent / "share/worldmodel/python"
sys.path.insert(0, str(PYTHON_ROOT))
from src.external_xarm_semantic_trajectory_audit import audit_external_xarm_semantic_trajectories

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate1", type=Path, default=ROOT / "data/round-663-external-xarm-source-evidence.json")
    parser.add_argument("--policy", type=Path, default=ROOT / "specs/round663_gate2_xarm_semantic_trajectory_audit_policy.json")
    parser.add_argument("--cache-root", type=Path, default=ROOT / "data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(); result = audit_external_xarm_semantic_trajectories(args.gate1, args.policy, args.cache_root)
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output: args.output.write_text(payload, encoding="utf-8")
    else: print(payload, end="")
    return 0
if __name__ == "__main__": raise SystemExit(main())
