"""Conform and bind a training backend to a compiled job."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.training_backend_conformance import bind_training_backend
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--job",required=True,type=Path);p.add_argument("--backend",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args();print(json.dumps(bind_training_backend(a.job,a.backend,a.output),indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
