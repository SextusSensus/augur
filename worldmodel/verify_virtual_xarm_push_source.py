#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.virtual_xarm_push_source import verify_virtual_xarm_push_source
def main()->int:
 p=argparse.ArgumentParser(description="Verify the Round 664 nonvisual virtual-xArm push source");p.add_argument("--predecessor",type=Path,default=ROOT/"data/round-663-packaging-regression-seal-evidence.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round664_gate1_virtual_xarm_push_source_contract.json");p.add_argument("--cache-root",type=Path,default=ROOT/"data/external-cache/lerobot-xarm-push-medium-50352b1");p.add_argument("--output",type=Path,default=ROOT/"data/round-664-virtual-xarm-push-source-certificate.json");a=p.parse_args();result=verify_virtual_xarm_push_source(a.predecessor,a.contract,a.cache_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output.exists() and json.loads(a.output.read_text(encoding="utf-8"))!=result:raise ValueError("existing source certificate differs")
 a.output.write_text(payload,encoding="utf-8");print(payload,end="");return 0
if __name__=="__main__":raise SystemExit(main())
