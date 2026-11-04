#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_counterfactual_effect_metrics import build_counterfactual_effect_report
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("policy",type=Path);p.add_argument("causal",type=Path);p.add_argument("commitment",type=Path);p.add_argument("opening",type=Path);p.add_argument("request",type=Path);p.add_argument("output",type=Path);a=p.parse_args();r=build_counterfactual_effect_report(a.policy,a.causal,a.commitment,a.opening,a.request,a.output);print(r["report"]["counterfactual_report_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
