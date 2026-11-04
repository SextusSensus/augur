from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.anti_fixture_provenance_witness_chain import ProvenanceWitnessChainError,compile_provenance_witness_chain
def main()->int:
 p=argparse.ArgumentParser(description="Verify an ordered anti-fixture provenance witness chain.");p.add_argument("--gate5-evidence",type=Path,required=True);p.add_argument("--chain",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_provenance_witness_chain(a.gate5_evidence,a.chain)
 except (ProvenanceWitnessChainError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["provenance_witness_chain_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
