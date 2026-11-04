#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PYTHON_ROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python"
sys.path.insert(0,str(PYTHON_ROOT))
from src.external_ur5_source import verify_external_ur5_source
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--predecessor",type=Path,default=ROOT/"data/round-661-packaging-regression-seal-evidence.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round662_gate1_external_ur5_source_contract.json");p.add_argument("--cache-root",type=Path,default=ROOT/"data/external-cache/lerobot-berkeley-autolab-ur5-c4e26a6");p.add_argument("--output",type=Path);a=p.parse_args();result=verify_external_ur5_source(a.predecessor,a.contract,a.cache_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n";
 if a.output:a.output.write_text(payload,encoding="utf-8")
 else:print(payload,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
