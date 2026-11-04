#!/usr/bin/env python3
"""Build Round 637 one-file independent collection workflow."""
from pathlib import Path
from src.body_conditioned_independent_collection_workflow import build_independent_collection_workflow
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_independent_collection_workflow(ROOT/"examples/round637_collection_workflow/workflow.json",ROOT,ROOT/"packages/round-637-independent-collection-workflow");print(result["manifest"]["workflow_bundle_id"])
