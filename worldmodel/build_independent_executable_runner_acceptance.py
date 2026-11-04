#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.independent_executable_runner_acceptance import build_acceptance
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--evidence-dir",type=Path,required=True);parser.add_argument("--export-package",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();result=build_acceptance(args.evidence_dir,args.export_package,args.output);print(result["acceptance"]["acceptance_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
