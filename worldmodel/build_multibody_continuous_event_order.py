#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.multibody_continuous_event_order import compile_multibody_continuous_event_order


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("gate2","gate1","predecessor","mesh","scene","candidate_query","event_query","output"):
        parser.add_argument("--" + name.replace("_", "-"), dest=name, type=Path, required=True)
    args = parser.parse_args()
    value = compile_multibody_continuous_event_order(args.gate2,args.gate1,args.predecessor,args.mesh,args.scene,args.candidate_query,args.event_query)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
