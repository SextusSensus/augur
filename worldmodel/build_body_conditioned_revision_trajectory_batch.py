#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_revision_trajectory_batch import build_revision_batch

def main()->int:
    p=argparse.ArgumentParser();p.add_argument("batch",type=Path);p.add_argument("objective_package",type=Path);p.add_argument("objective_source",type=Path);p.add_argument("seal",type=Path);p.add_argument("verdict",type=Path);p.add_argument("long_horizon",type=Path);p.add_argument("uncertainty",type=Path);p.add_argument("counterfactual",type=Path);p.add_argument("output",type=Path);a=p.parse_args();evidence={k:getattr(a,k) for k in ("seal","verdict","long_horizon","uncertainty","counterfactual")};result=build_revision_batch(a.batch,a.objective_package,a.objective_source,evidence,a.output);print(result["batch"]["revision_batch_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
