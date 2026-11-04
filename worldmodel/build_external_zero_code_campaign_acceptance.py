from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_zero_code_campaign_acceptance import ZeroCodeJourneyError,compile_zero_code_journey
def main()->int:
 p=argparse.ArgumentParser(description="Verify the declarative zero-code external campaign acceptance journey.");p.add_argument("--workflow",type=Path,required=True);p.add_argument("--evidence-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:result=compile_zero_code_journey(a.workflow,a.evidence_root)
 except (ZeroCodeJourneyError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(result["zero_code_journey_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
