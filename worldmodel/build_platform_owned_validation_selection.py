#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_validation_selection import build_selection
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--candidates",type=Path,required=True);parser.add_argument("--intake",type=Path,required=True);parser.add_argument("--authorization",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();result=build_selection(args.candidates,args.intake,args.authorization,args.output);print(result["selection"]["selection_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
