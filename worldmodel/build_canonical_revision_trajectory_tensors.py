#!/usr/bin/env python3
"""Build platform-owned canonical recurrent trajectory tensors."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from src.canonical_revision_trajectory_tensorizer import build_tensors
ROOT=Path(__file__).resolve().parent
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path,default=ROOT/"examples/round640_canonical_tensorizer/tensorizer.json");parser.add_argument("--architecture",type=Path,default=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json");parser.add_argument("--batch",type=Path,default=ROOT/"packages/round-639-revision-trajectory-batch/revision_batch.json");parser.add_argument("--output",type=Path,default=ROOT/"packages/round-640-canonical-revision-trajectory-tensors");args=parser.parse_args();result=build_tensors(args.source,args.architecture,args.batch,args.output)["tensors"];print(json.dumps({"status":"pass","canonical_tensor_bundle_id":result["canonical_tensor_bundle_id"],"shapes":result["shapes"],"user_loader_code_required":result["user_loader_code_required"],"actual_training_executed":result["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
