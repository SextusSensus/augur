#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED=SCRIPT_DIR.parent/"share/worldmodel/python"
if (INSTALLED/"src").is_dir():sys.path.insert(0,str(INSTALLED))
from src.unified_coupled_multicontact_provider import UnifiedCoupledMulticontactProviderError,compile_unified_coupled_multicontact_provider
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--request",type=Path,required=True);p.add_argument("--evidence-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:v=compile_unified_coupled_multicontact_provider(a.request,a.evidence_root)
 except (UnifiedCoupledMulticontactProviderError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(v["unified_multicontact_transition_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
