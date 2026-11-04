from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.global_tetrahedral_mechanics_assembly import GlobalAssemblyError,compile_global_tetrahedral_assembly
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_global_tetrahedral_assembly(a.gate1_evidence,a.mesh,a.request)
 except (GlobalAssemblyError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["global_assembly_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
