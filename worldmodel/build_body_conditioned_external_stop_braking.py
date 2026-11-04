#!/usr/bin/env python3
"""Build Round 636 Gate-7 independent stop/braking qualification."""
from pathlib import Path
from build_body_conditioned_external_paired_traces import PAIRED_TRACE_ARGS
from src.body_conditioned_external_stop_braking import build_stop_braking_package
ROOT=Path(__file__).resolve().parent
PAIRED_PACKAGE_ARGS=(ROOT/"packages/round-636-external-paired-traces",*PAIRED_TRACE_ARGS)
STOP_BRAKING_ARGS=(ROOT/"examples/round636_stop_braking/manifest.json",PAIRED_PACKAGE_ARGS)
if __name__=="__main__":
 result=build_stop_braking_package(*STOP_BRAKING_ARGS,ROOT/"packages/round-636-external-stop-braking");print(result["stop_braking"]["stop_braking_qualification_id"])
