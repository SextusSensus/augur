#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_controlled_trajectory_opening import build_controlled_trajectory_opening
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("request",type=Path);p.add_argument("targets",type=Path);p.add_argument("causal_package",type=Path);p.add_argument("commitment_package",type=Path);p.add_argument("output",type=Path);a=p.parse_args();r=build_controlled_trajectory_opening(a.request,a.targets,a.causal_package,a.commitment_package,a.output);print(r["opening"]["trajectory_opening_receipt"]);return 0
if __name__=="__main__":raise SystemExit(main())
