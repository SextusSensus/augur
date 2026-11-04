from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.deformable_contact_friction import DeformableContactFrictionError,compile_deformable_contact_step
def main()->int:
 p=argparse.ArgumentParser(description="Compute a verified deformable unilateral-contact and friction step.");p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--gate2-evidence",type=Path,required=True);p.add_argument("--gate3-evidence",type=Path,required=True);p.add_argument("--gate4-evidence",type=Path,required=True);p.add_argument("--gate5-evidence",type=Path,required=True);p.add_argument("--state",type=Path,required=True);p.add_argument("--contact",type=Path,required=True);p.add_argument("--time-step-s",type=float,required=True);p.add_argument("--max-iterations",type=int,default=30);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_deformable_contact_step(a.gate1_evidence,a.gate2_evidence,a.gate3_evidence,a.gate4_evidence,a.gate5_evidence,a.state,a.contact,a.time_step_s,a.max_iterations)
 except (DeformableContactFrictionError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["contact_step_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
