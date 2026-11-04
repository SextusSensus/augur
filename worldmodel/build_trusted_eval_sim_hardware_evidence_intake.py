from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.trusted_eval_sim_hardware_evidence_intake import TrustedEvidenceIntakeError,compile_trusted_evidence_intake
def main()->int:
 p=argparse.ArgumentParser(description="Verify evaluation, simulation, and hardware evidence payloads without promoting fixtures.");p.add_argument("--gate7-evidence",type=Path,required=True);p.add_argument("--bundle",type=Path,required=True);p.add_argument("--proofs",type=Path,required=True);p.add_argument("--evaluation",type=Path,required=True);p.add_argument("--simulation",type=Path,required=True);p.add_argument("--hardware",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_trusted_evidence_intake(a.gate7_evidence,a.bundle,a.proofs,a.evaluation,a.simulation,a.hardware)
 except (TrustedEvidenceIntakeError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["trusted_evidence_intake_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
