from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.boundary_face_friction_quadrature import SurfaceFrictionQuadratureError,compile_boundary_face_friction_quadrature
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate5-evidence",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_boundary_face_friction_quadrature(a.gate5_evidence,a.mesh,a.request)
 except (SurfaceFrictionQuadratureError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["surface_quadrature_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
