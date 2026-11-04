#!/usr/bin/env python3
"""Compile the one-file no-code external training job."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.platform_owned_single_command_job import build_job
ROOT=Path(__file__).resolve().parent
def paths(a):return {"architecture":a.architecture,"tensors":a.tensors,"engine":a.engine,"checkpoint":a.checkpoint,"lifecycle":a.lifecycle,"compute":a.compute}
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_single_command_job/job.json");p.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");p.add_argument("--tensors",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json");p.add_argument("--engine",type=Path,default=ROOT/"packages/round-640-platform-owned-training-engine/engine_report.json");p.add_argument("--checkpoint",type=Path,default=ROOT/"packages/round-640-platform-owned-initial-checkpoint/checkpoint.json");p.add_argument("--lifecycle",type=Path,default=ROOT/"packages/round-640-platform-owned-evaluation-lifecycle/evaluation_lifecycle.json");p.add_argument("--compute",type=Path,default=ROOT/"packages/round-640-platform-owned-compute-portability/compute_report.json");p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-platform-owned-single-command-job");a=p.parse_args();r=build_job(a.source,paths(a),a.output)["job"];print(json.dumps({"status":"pass","compiled_job_id":r["compiled_job_id"],"preflight_status":r["preflight"]["status"],"user_code_files_required":r["user_code_files_required"],"user_callbacks_required":r["user_callbacks_required"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
