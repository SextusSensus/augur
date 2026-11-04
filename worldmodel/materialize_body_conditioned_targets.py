#!/usr/bin/env python3
"""Materialize graph residual/event SafeTensors without training."""
import argparse,json
from pathlib import Path
from src.body_conditioned_target_materialization import build_target_package
parser=argparse.ArgumentParser();parser.add_argument("--dataset",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();print(json.dumps(build_target_package(args.dataset,args.output),indent=2,sort_keys=True))
