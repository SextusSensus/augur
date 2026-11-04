#!/usr/bin/env python3
"""Build the deterministic compute-capability report."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.platform_owned_compute_portability import build_compute_report
ROOT=Path(__file__).resolve().parent
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_compute_portability/compute.json");p.add_argument("--forward",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json");p.add_argument("--lifecycle",type=Path,default=ROOT/"packages/round-640-platform-owned-evaluation-lifecycle/evaluation_lifecycle.json");p.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");p.add_argument("--tensors",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-platform-owned-compute-portability");a=p.parse_args();r=build_compute_report(a.source,a.forward,a.lifecycle,a.architecture,a.tensors,a.output)["report"];print(json.dumps({"status":"pass","compute_report_id":r["compute_report_id"],"selected_default_device":r["selected_default_device"],"cpu_reference_verified":r["cpu_reference_verified"],"cuda_claim":r["cuda_claim"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
