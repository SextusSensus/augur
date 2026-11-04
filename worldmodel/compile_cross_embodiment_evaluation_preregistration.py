#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.cross_embodiment_evaluation_preregistration import compile_cross_embodiment_evaluation_preregistration
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser=argparse.ArgumentParser(description="Freeze the Round 661 cross-embodiment experiment before model initialization")
    parser.add_argument("--gate4-evidence",type=Path,default=Path("data/round-661-shared-typed-transition-tensorization-evidence.json"))
    parser.add_argument("--tensorization-certificate",type=Path,default=Path("data/round-661-shared-typed-transition-tensorization-certificate.json"))
    parser.add_argument("--policy",type=Path,default=Path("specs/round661_gate5_cross_embodiment_evaluation_policy.json"))
    parser.add_argument("--architecture-source",type=Path,default=Path("src/typed_token_dynamics.py"))
    parser.add_argument("--bundle-root",type=Path,default=Path("data/round-661-shared-typed-transition-tensors"))
    parser.add_argument("--output",type=Path,default=Path("data/round-661-cross-embodiment-evaluation-preregistration-certificate.json"))
    args=parser.parse_args();result=compile_cross_embodiment_evaluation_preregistration(args.gate4_evidence,args.tensorization_certificate,args.policy,args.architecture_source,args.bundle_root)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
