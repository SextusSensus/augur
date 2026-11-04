from __future__ import annotations
import argparse,json
from pathlib import Path
from src.conforming_tetrahedral_mesh_contract import compile_conforming_mesh_contract
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--mesh",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
 receipt=compile_conforming_mesh_contract(args.mesh);args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
