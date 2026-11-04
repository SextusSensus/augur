#!/usr/bin/env python3
"""Build Round 636 Gate-6 paired simulator/hardware trace qualification."""
from pathlib import Path
from build_body_conditioned_external_calibration_support import CALIBRATION_ARGS
from src.body_conditioned_external_paired_traces import build_paired_trace_package
ROOT=Path(__file__).resolve().parent
CALIBRATION_PACKAGE_ARGS=(ROOT/"packages/round-636-external-calibration-support",*CALIBRATION_ARGS)
PAIRED_TRACE_ARGS=(ROOT/"examples/round636_paired_traces/manifest.json",CALIBRATION_PACKAGE_ARGS)
if __name__=="__main__":
 result=build_paired_trace_package(*PAIRED_TRACE_ARGS,ROOT/"packages/round-636-external-paired-traces");print(result["paired_traces"]["paired_trace_qualification_id"])
