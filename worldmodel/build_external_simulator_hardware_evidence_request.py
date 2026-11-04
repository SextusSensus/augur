from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_simulator_hardware_evidence_request import EvidenceRequestError,compile_evidence_request
def main()->int:
 p=argparse.ArgumentParser(description="Verify a request-only simulator and hardware evidence specification.");p.add_argument("--gate7-evidence",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:result=compile_evidence_request(a.gate7_evidence,a.request,a.signature)
 except (EvidenceRequestError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(result["evidence_request_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
