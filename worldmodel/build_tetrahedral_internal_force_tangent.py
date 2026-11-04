from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.tetrahedral_internal_force_tangent import TetrahedralForceTangentError,compile_tetrahedral_internal_force_tangent
def main()->int:
 p=argparse.ArgumentParser(description="Compute verified tetrahedral internal forces and a consistent tangent.");p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--gate2-evidence",type=Path,required=True);p.add_argument("--gate3-evidence",type=Path,required=True);p.add_argument("--state",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_tetrahedral_internal_force_tangent(a.gate1_evidence,a.gate2_evidence,a.gate3_evidence,a.state)
 except (TetrahedralForceTangentError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["force_tangent_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
