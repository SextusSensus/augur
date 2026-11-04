#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.final_test_execution_envelope import inspect_final_test_execution,prepare_final_test_execution
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("prepare")
 for name in ("job","binding","run","dataset","output"):a.add_argument(f"--{name}",type=Path,required=True)
 a.add_argument("--worker",required=True);a.add_argument("--tick",type=int,required=True);b=sub.add_parser("inspect");b.add_argument("--output",type=Path,required=True);b.add_argument("--run",type=Path);x=p.parse_args();result=inspect_final_test_execution(x.output,x.run) if x.command=="inspect" else prepare_final_test_execution(x.job,x.binding,x.run,x.worker,x.tick,x.dataset,x.output);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
