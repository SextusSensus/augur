#!/usr/bin/env python3
"""Build a zero-step body-conditioned PyTorch package from job JSON."""
import argparse
import json
from pathlib import Path
from src.body_conditioned_training_binding import bind_body_conditioned_training_job

parser=argparse.ArgumentParser();parser.add_argument("--job",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
print(json.dumps(bind_body_conditioned_training_job(args.job,args.output),indent=2,sort_keys=True))
