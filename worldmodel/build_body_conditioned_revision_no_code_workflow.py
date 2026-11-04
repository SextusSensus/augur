#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from src.body_conditioned_revision_no_code_workflow import build_revision_workflow
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("workflow",type=Path);p.add_argument("source_root",type=Path);p.add_argument("output",type=Path);a=p.parse_args();r=build_revision_workflow(a.workflow,a.source_root,a.output);print(r["summary"]["workflow_bundle_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
