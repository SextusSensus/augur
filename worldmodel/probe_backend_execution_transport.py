#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.backend_execution_transport import inspect_backend_transport_result,probe_backend_execution_transport
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("probe");a.add_argument("--envelope",type=Path,required=True);a.add_argument("--driver",type=Path,required=True);a.add_argument("--output",type=Path,required=True);b=sub.add_parser("inspect");b.add_argument("--output",type=Path,required=True);x=p.parse_args();result=inspect_backend_transport_result(x.output) if x.command=="inspect" else probe_backend_execution_transport(x.envelope,x.driver,x.output);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
