#!/usr/bin/env python3
"""Execute the platform-owned model's deterministic forward-only fixture."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.builtin_physical_recurrent_model import build_forward_report
ROOT=Path(__file__).resolve().parent
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_builtin_model/model.json");p.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");p.add_argument("--tensors",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-model-report");a=p.parse_args();r=build_forward_report(a.source,a.architecture,a.tensors,a.output)["report"];print(json.dumps({"status":"pass","forward_report_id":r["forward_report_id"],"parameter_count":r["parameter_count"],"output_shapes":r["output_shapes"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
