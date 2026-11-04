#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.external_ur5_semantic_trajectory_audit import audit_external_ur5_semantic_trajectories
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate1",type=Path,default=ROOT/"data/round-662-external-ur5-source-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round662_gate2_ur5_semantic_trajectory_audit_policy.json");p.add_argument("--cache-root",type=Path,default=ROOT/"data/external-cache/lerobot-berkeley-autolab-ur5-c4e26a6");p.add_argument("--output",type=Path);a=p.parse_args();result=audit_external_ur5_semantic_trajectories(a.gate1,a.policy,a.cache_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n";
 if a.output:a.output.write_text(payload,encoding="utf-8")
 else:print(payload,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
