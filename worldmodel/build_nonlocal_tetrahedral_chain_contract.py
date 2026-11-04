#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.nonlocal_tetrahedral_chain_contract import compile_nonlocal_tetrahedral_chain
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--predecessor",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();value=compile_nonlocal_tetrahedral_chain(a.predecessor,a.mesh);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
