from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.self_contact_topology_exclusion import SelfContactTopologyError,compile_self_contact_topology_exclusion
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate6-evidence",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--query",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_self_contact_topology_exclusion(a.gate6_evidence,a.mesh,a.query)
 except (SelfContactTopologyError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["self_contact_topology_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
