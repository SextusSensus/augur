from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.monolithic_equality_contact_solve import MonolithicConstraintError,compile_monolithic_equality_contact_solve
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--gate3-evidence",type=Path,required=True);p.add_argument("--gate4-evidence",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--rest-request",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_monolithic_equality_contact_solve(a.gate1_evidence,a.gate3_evidence,a.gate4_evidence,a.mesh,a.rest_request,a.request)
 except (MonolithicConstraintError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["monolithic_solve_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
