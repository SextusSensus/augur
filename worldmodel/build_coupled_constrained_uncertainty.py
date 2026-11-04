from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.coupled_constrained_uncertainty import CoupledConstrainedUncertaintyError,compile_coupled_constrained_uncertainty
def main()->int:
 p=argparse.ArgumentParser(description="Solve and certify coupled deformable/closed-chain constraints over uncertainty corners.")
 for name in range(1,8):p.add_argument(f"--gate{name}-evidence",type=Path,required=True)
 p.add_argument("--deformable-state",type=Path,required=True);p.add_argument("--contact",type=Path,required=True);p.add_argument("--closed-chain-state",type=Path,required=True);p.add_argument("--uncertainty",type=Path,required=True);p.add_argument("--time-step-s",type=float,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_coupled_constrained_uncertainty(*[getattr(a,f"gate{name}_evidence") for name in range(1,8)],a.deformable_state,a.contact,a.closed_chain_state,a.uncertainty,a.time_step_s)
 except (CoupledConstrainedUncertaintyError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["coupled_constraint_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
