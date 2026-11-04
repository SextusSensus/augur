"""Compile a unified training job without starting training."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.training_job_compiler import compile_training_job
def main()->int:
    parser=argparse.ArgumentParser(description="Validate and compile a no-code worldmodel training job")
    parser.add_argument("--project",required=True,type=Path)
    print(json.dumps(compile_training_job(parser.parse_args().project),indent=2,sort_keys=True));return 0
if __name__=="__main__": raise SystemExit(main())
