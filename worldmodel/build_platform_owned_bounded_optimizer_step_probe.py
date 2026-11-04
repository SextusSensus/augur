#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.platform_owned_bounded_optimizer_step import build_step_probe
def main()->int:
    parser=argparse.ArgumentParser()
    for name in ("architecture","tensors","objective","authorization","sampler-plan","sampler-state","output"):parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args();result=build_step_probe(args.architecture,args.tensors,args.objective,args.authorization,args.sampler_plan,args.sampler_state,args.output);print(result["probe"]["step_probe_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
