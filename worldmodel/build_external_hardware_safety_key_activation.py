from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_hardware_safety_key_activation import HardwareSafetyKeyActivationError,compile_hardware_safety_key_activation
def main()->int:
 p=argparse.ArgumentParser(description="Verify unanchored hardware-operator and safety-approver key activation requests.");p.add_argument("--gate3-evidence",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--proofs",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:result=compile_hardware_safety_key_activation(a.gate3_evidence,a.request,a.proofs)
 except (HardwareSafetyKeyActivationError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(result["hardware_safety_key_activation_request_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
