from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.trusted_external_training_run_intake import TrustedTrainingRunIntakeError,compile_trusted_training_run_intake
def main()->int:
 p=argparse.ArgumentParser(description="Verify direct training-run payload integrity without promoting fixture evidence.");p.add_argument("--gate6-evidence",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--checkpoint",type=Path,required=True);p.add_argument("--optimizer",type=Path,required=True);p.add_argument("--metrics",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_trusted_training_run_intake(a.gate6_evidence,a.manifest,a.signature,a.checkpoint,a.optimizer,a.metrics)
 except (TrustedTrainingRunIntakeError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["trusted_training_run_intake_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
