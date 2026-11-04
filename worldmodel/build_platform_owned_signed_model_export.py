#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_signed_model_export import build_export
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--checkpoint",type=Path,required=True);parser.add_argument("--evidence-dir",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();result=build_export(args.checkpoint,args.evidence_dir,args.output);print(result["export"]["export_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
