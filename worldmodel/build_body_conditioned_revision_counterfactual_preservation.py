#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_revision_counterfactual_preservation import build_counterfactual_preservation
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("predictions",type=Path);p.add_argument("loss_package",type=Path);p.add_argument("batch_package",type=Path);p.add_argument("batch_source",type=Path);p.add_argument("objective_package",type=Path);p.add_argument("objective_source",type=Path);p.add_argument("seal",type=Path);p.add_argument("verdict",type=Path);p.add_argument("long_horizon",type=Path);p.add_argument("uncertainty",type=Path);p.add_argument("counterfactual",type=Path);p.add_argument("output",type=Path);a=p.parse_args();e={k:getattr(a,k) for k in ("seal","verdict","long_horizon","uncertainty","counterfactual")};r=build_counterfactual_preservation(a.predictions,a.loss_package,a.batch_package,a.batch_source,a.objective_package,a.objective_source,e,a.output);print(r["report"]["counterfactual_preservation_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
