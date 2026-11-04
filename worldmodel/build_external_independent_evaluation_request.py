from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_independent_evaluation_request import EvaluationRequestError,compile_evaluation_request
def main()->int:
 p=argparse.ArgumentParser(description="Verify a frozen independent learned-quality evaluation request.");p.add_argument("--run-intake",type=Path,required=True);p.add_argument("--blind-reservation",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_evaluation_request(a.run_intake,a.blind_reservation,a.request,a.signature)
 except (EvaluationRequestError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["evaluation_request_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
