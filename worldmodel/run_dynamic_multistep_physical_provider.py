#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if P.is_dir():sys.path.insert(0,str(P))
from src.dynamic_multistep_physical_provider import compile_dynamic_multistep_physical_provider
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--request",type=Path,required=True);p.add_argument("--examples-root",type=Path,required=True);p.add_argument("--evidence-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_dynamic_multistep_physical_provider(a.request,a.examples_root,a.evidence_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");return 0
if __name__=="__main__":raise SystemExit(main())
