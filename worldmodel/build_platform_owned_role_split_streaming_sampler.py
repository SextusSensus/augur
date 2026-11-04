#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_role_split_streaming_sampler import build_sampler
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--intake",type=Path,required=True);parser.add_argument("--authorization",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();result=build_sampler(args.intake,args.authorization,args.output);print(result["plan"]["sampler_plan_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
