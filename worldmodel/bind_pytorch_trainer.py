#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.pytorch_trainer_adapter import bind_pytorch_trainer_adapter,inspect_pytorch_trainer_adapter
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("bind");a.add_argument("--spec",type=Path,required=True);a.add_argument("--output",type=Path,required=True);b=sub.add_parser("inspect");b.add_argument("--output",type=Path,required=True);x=p.parse_args();result=inspect_pytorch_trainer_adapter(x.output) if x.command=="inspect" else bind_pytorch_trainer_adapter(x.spec,x.output);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
