#!/usr/bin/env python3
"""Compile a company body-conditioned mapping using JSON only."""
import argparse,json
from pathlib import Path
from src.body_conditioned_company_mapping import compile_company_mapping
parser=argparse.ArgumentParser();parser.add_argument("--config",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();print(json.dumps(compile_company_mapping(args.config,args.output),indent=2,sort_keys=True))
