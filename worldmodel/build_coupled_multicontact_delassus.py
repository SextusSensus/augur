#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.coupled_multicontact_delassus import compile_coupled_multicontact_delassus


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("gate1","gate2","gate3","predecessor","mesh","scenario","event-query","jacobian-query","query"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    value = compile_coupled_multicontact_delassus(args.gate1,args.gate2,args.gate3,args.predecessor,args.mesh,args.scenario,args.event_query,args.jacobian_query,args.query)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
