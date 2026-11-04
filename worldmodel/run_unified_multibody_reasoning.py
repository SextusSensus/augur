#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.unified_multibody_reasoning_provider import compile_unified_multibody_reasoning
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--request",type=Path,required=True);p.add_argument("--examples-root",type=Path,required=True);p.add_argument("--evidence-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();v=compile_unified_multibody_reasoning(a.request,a.examples_root,a.evidence_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
