from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_signed_execution_authorization import ExecutionAuthorizationError,compile_execution_authorization
def main()->int:
 p=argparse.ArgumentParser(description="Verify a signed external execution authorization without running it.");p.add_argument("--compute-envelope",type=Path,required=True);p.add_argument("--blind-reservation",type=Path,required=True);p.add_argument("--authorization",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_execution_authorization(a.compute_envelope,a.blind_reservation,a.authorization,a.signature)
 except (ExecutionAuthorizationError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["execution_authorization_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
