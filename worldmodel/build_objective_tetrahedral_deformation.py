from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.objective_tetrahedral_deformation import ObjectiveDeformationError,compile_objective_deformation
def main()->int:
 p=argparse.ArgumentParser(description="Compute and verify objective tetrahedral deformation and polar factors.");p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--state",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_objective_deformation(a.gate1_evidence,a.state)
 except (ObjectiveDeformationError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["objective_deformation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
