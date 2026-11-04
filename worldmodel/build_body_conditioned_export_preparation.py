#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_export_preparation import build_export_package
if __name__=="__main__":
 r=Path(__file__).resolve().parent;x=build_export_package(r/"packages/round-633-body-conditioned-evaluation-lifecycle",r/"packages/round-633-body-conditioned-validation-selection",r/"packages/round-633-body-conditioned-initial-checkpoint",r/"packages/round-633-body-conditioned-training-recipe",r/"data",r/"packages/round-633-body-conditioned-export-fixture");print(x["export"]["export_id"])
