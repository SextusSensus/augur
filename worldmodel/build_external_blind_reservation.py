from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_blind_evaluation_reservation import BlindReservationError,compile_blind_reservation
def main()->int:
 p=argparse.ArgumentParser(description="Verify an evaluator-owned target-hidden reservation.");p.add_argument("--compute-envelope",type=Path,required=True);p.add_argument("--reservation",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_blind_reservation(a.compute_envelope,a.reservation,a.signature)
 except (BlindReservationError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["blind_reservation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
