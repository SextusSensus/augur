#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.consecutive_fresh_feedback_revalidation import compile_consecutive_fresh_feedback
def main()->int:
 p=argparse.ArgumentParser()
 for n in ("fresh-gate7","fresh-gate6","fresh-gate5","fresh-gate4","fresh-gate3","fresh-gate2","fresh-gate1","seal","round650-gate3","round650-gate2","round650-gate1","round649-seal","request","examples-root","evidence-root","action","event-query","transition-query","reconciliation-query","geometry-query","jacobian-query","mesh","scene","operator-query","response-query","branch-query","feedback-query","output"):p.add_argument("--"+n,type=Path,required=True)
 a=p.parse_args();r=compile_consecutive_fresh_feedback(a.fresh_gate7,a.fresh_gate6,a.fresh_gate5,a.fresh_gate4,a.fresh_gate3,a.fresh_gate2,a.fresh_gate1,a.seal,a.round650_gate3,a.round650_gate2,a.round650_gate1,a.round649_seal,a.request,a.examples_root,a.evidence_root,a.action,a.event_query,a.transition_query,a.reconciliation_query,a.geometry_query,a.jacobian_query,a.mesh,a.scene,a.operator_query,a.response_query,a.branch_query,a.feedback_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
