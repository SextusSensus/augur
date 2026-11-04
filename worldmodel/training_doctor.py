#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.training_environment_doctor import assess_training_environment,capture_training_environment,inspect_training_environment_assessment
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("snapshot");a.add_argument("--output",type=Path,required=True);b=sub.add_parser("assess");b.add_argument("--launch",type=Path,required=True);b.add_argument("--snapshot",type=Path,required=True);b.add_argument("--output",type=Path,required=True);c=sub.add_parser("inspect");c.add_argument("--output",type=Path,required=True);x=p.parse_args();result=capture_training_environment(x.output) if x.command=="snapshot" else inspect_training_environment_assessment(x.output) if x.command=="inspect" else assess_training_environment(x.launch,x.snapshot,x.output);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
