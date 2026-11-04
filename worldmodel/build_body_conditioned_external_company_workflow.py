#!/usr/bin/env python3
"""Build Round 636 Gate-9 one-file company qualification workflow."""
from pathlib import Path
from src.body_conditioned_external_company_workflow import build_company_workflow_package
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_company_workflow_package(ROOT/"examples/round636_company_workflow/workflow.json",ROOT/"packages/round-636-external-company-workflow");print(result["manifest"]["workflow_bundle_id"])
