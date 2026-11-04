#!/usr/bin/env python3
"""Collate isolated graph batches from dataset and target packages."""
import argparse,json
from pathlib import Path
from src.body_conditioned_batch_collation import build_batch_package
parser=argparse.ArgumentParser();parser.add_argument("--dataset",type=Path,required=True);parser.add_argument("--targets",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();print(json.dumps(build_batch_package(args.dataset,args.targets,args.output),indent=2,sort_keys=True))
