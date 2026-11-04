from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_evidence_trust_policy import TrustPolicyError,compile_trust_policy
def main()->int:
 p=argparse.ArgumentParser(description="Verify an unanchored external evidence trust policy.");p.add_argument("--round643-seal",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:result=compile_trust_policy(a.round643_seal,a.policy)
 except (TrustPolicyError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(result["trust_policy_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
