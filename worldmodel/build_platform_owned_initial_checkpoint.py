#!/usr/bin/env python3
"""Build the platform-owned initialized SafeTensors checkpoint."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.platform_owned_initial_checkpoint import build_initial_checkpoint
ROOT=Path(__file__).resolve().parent
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_checkpoint/checkpoint.json");p.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");p.add_argument("--tensors",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json");p.add_argument("--forward",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json");p.add_argument("--engine",type=Path,default=ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-platform-owned-initial-checkpoint");a=p.parse_args();r=build_initial_checkpoint(a.source,a.architecture,a.tensors,a.forward,a.engine,a.output);print(json.dumps({"status":"pass","checkpoint_id":r["checkpoint_id"],"parameter_digest":r["parameter_digest"],"resume_exact":r["resume_exact"],"optimizer_steps":r["optimizer_steps"],"training_executed":r["training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
