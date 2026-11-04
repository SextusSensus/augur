from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.hyperelastic_energy_stress import HyperelasticMaterialError,compile_hyperelastic_energy_stress
def main()->int:
 p=argparse.ArgumentParser(description="Compute a verified objective hyperelastic energy and stress receipt.");p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--gate2-evidence",type=Path,required=True);p.add_argument("--state",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_hyperelastic_energy_stress(a.gate1_evidence,a.gate2_evidence,a.state)
 except (HyperelasticMaterialError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["hyperelastic_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
