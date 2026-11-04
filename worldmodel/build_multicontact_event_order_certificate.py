#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.multicontact_event_order_certificate import compile_multicontact_event_order


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("gate1","predecessor","mesh","scenario","query"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    value = compile_multicontact_event_order(args.gate1,args.predecessor,args.mesh,args.scenario,args.query)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
