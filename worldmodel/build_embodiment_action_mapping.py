#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.canonical_embodiment_action_mapping import compile_embodiment_action_mapping
def main()->int:
 p=argparse.ArgumentParser()
 for n in ("gate7","gate6","gate5","gate4","gate3","gate2","gate1","request","examples-root","evidence-root","action","event-query","transition-query","attribution-query","evaluation-query","minimax-query","replan-query","mapping-query","output"):p.add_argument("--"+n,type=Path,required=True)
 a=p.parse_args();r=compile_embodiment_action_mapping(a.gate7,a.gate6,a.gate5,a.gate4,a.gate3,a.gate2,a.gate1,a.request,a.examples_root,a.evidence_root,a.action,a.event_query,a.transition_query,a.attribution_query,a.evaluation_query,a.minimax_query,a.replan_query,a.mapping_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
