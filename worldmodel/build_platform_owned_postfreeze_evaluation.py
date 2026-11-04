#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_postfreeze_evaluation import build_evaluation
def main()->int:
    parser=argparse.ArgumentParser()
    for name in ("request","selection","intake","authorization","output"):parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args();result=build_evaluation(args.request,args.selection,args.intake,args.authorization,args.output);print(result["evaluation"]["evaluation_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
