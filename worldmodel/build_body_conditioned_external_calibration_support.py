#!/usr/bin/env python3
"""Build Round 636 Gate-5 external calibration/support qualification."""
from pathlib import Path
from build_body_conditioned_external_heldout_dynamics import HELDOUT_ARGS
from src.body_conditioned_external_calibration_support import build_calibration_support_package
ROOT=Path(__file__).resolve().parent
HELDOUT_PACKAGE_ARGS=(ROOT/"packages/round-636-external-heldout-dynamics",*HELDOUT_ARGS)
CALIBRATION_ARGS=(ROOT/"examples/round636_calibration_support/manifest.json",HELDOUT_PACKAGE_ARGS)
if __name__=="__main__":
 result=build_calibration_support_package(*CALIBRATION_ARGS,ROOT/"packages/round-636-external-calibration-support");print(result["calibration_support"]["calibration_support_qualification_id"])
