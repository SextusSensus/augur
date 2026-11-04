#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_counterfactual_long_horizon_workflow import build_no_code_workflow
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("config",type=Path);p.add_argument("source_root",type=Path);p.add_argument("output",type=Path);a=p.parse_args();r=build_no_code_workflow(a.config,a.source_root,a.output);print(r["summary"]["workflow_bundle_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
