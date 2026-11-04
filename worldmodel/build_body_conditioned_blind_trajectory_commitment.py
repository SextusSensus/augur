#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_blind_trajectory_commitment import build_blind_trajectory_commitment
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("source",type=Path);parser.add_argument("causal_package",type=Path);parser.add_argument("output",type=Path);args=parser.parse_args();result=build_blind_trajectory_commitment(args.source,args.causal_package,args.output);print(result["commitment"]["trajectory_commitment_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
