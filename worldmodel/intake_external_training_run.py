from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_run_checkpoint_intake import ExternalRunIntakeError,compile_external_run_intake
def main()->int:
 p=argparse.ArgumentParser(description="Validate an externally returned run and SafeTensors checkpoint without promoting it.");p.add_argument("--authorization",type=Path,required=True);p.add_argument("--run",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_external_run_intake(a.authorization,a.run,a.signature)
 except (ExternalRunIntakeError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["external_run_intake_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
