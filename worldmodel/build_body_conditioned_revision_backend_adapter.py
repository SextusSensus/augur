#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_revision_backend_adapter import build_backend_adapter
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("adapter",type=Path)
    for role in ("objective","batch","reference_loss","horizon_drift","proper_uncertainty","selective_risk","counterfactual_preservation"):p.add_argument(role,type=Path)
    p.add_argument("output",type=Path);a=p.parse_args();e={role:getattr(a,role) for role in ("objective","batch","reference_loss","horizon_drift","proper_uncertainty","selective_risk","counterfactual_preservation")};r=build_backend_adapter(a.adapter,e,a.output);print(r["adapter"]["revision_backend_adapter_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
