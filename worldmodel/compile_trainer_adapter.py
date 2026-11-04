#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.trainer_adapter_spec import compile_trainer_adapter_spec,inspect_trainer_adapter_spec
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("compile");a.add_argument("--job",type=Path,required=True);a.add_argument("--output",type=Path,required=True);a.add_argument("--analytic-provider",type=Path);b=sub.add_parser("inspect");b.add_argument("--output",type=Path,required=True);x=p.parse_args();result=inspect_trainer_adapter_spec(x.output) if x.command=="inspect" else compile_trainer_adapter_spec(x.job,x.output,x.analytic_provider);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
