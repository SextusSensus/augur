#!/usr/bin/env python3
"""Compile and gradient-probe the platform-owned training engine without a step."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.platform_owned_training_engine import build_engine_report
ROOT=Path(__file__).resolve().parent
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_training_engine/engine.json");p.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");p.add_argument("--tensors",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json");p.add_argument("--forward",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json");p.add_argument("--objective",type=Path,default=ROOT/"packages/round-639-failure-directed-revision-objective/revision_objective.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-platform-owned-training-engine");a=p.parse_args();r=build_engine_report(a.source,a.architecture,a.tensors,a.forward,a.objective,a.output)["report"];print(json.dumps({"status":"pass","engine_report_id":r["engine_report_id"],"total_loss":r["diagnostics"]["total"],"gradient_elements":r["parameter_gradient_elements"],"optimizer_steps":r["optimizer_steps"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
