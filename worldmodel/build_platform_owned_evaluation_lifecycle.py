#!/usr/bin/env python3
"""Compile the external four-role single-use evaluation lifecycle."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.platform_owned_evaluation_lifecycle import build_lifecycle
ROOT=Path(__file__).resolve().parent
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_evaluation_lifecycle/lifecycle.json");p.add_argument("--engine",type=Path,default=ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json");p.add_argument("--checkpoint",type=Path,default=ROOT/"packages/round-640-platform-owned-initial-checkpoint/checkpoint.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-platform-owned-evaluation-lifecycle");a=p.parse_args();r=build_lifecycle(a.source,a.engine,a.checkpoint,a.output)["lifecycle"];print(json.dumps({"status":"pass","compiled_lifecycle_id":r["compiled_lifecycle_id"],"event_count":r["event_count"],"test_open_count":r["test_open_count"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
