#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.pytorch_user_training_runtime import run_user_training_fit
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("fit");a.add_argument("--launch",type=Path,required=True);a.add_argument("--output",type=Path,required=True);a.add_argument("--confirm",required=True);a.add_argument("--epochs",type=int);x=p.parse_args();print(json.dumps(run_user_training_fit(x.launch,x.output,x.confirm,x.epochs),sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
