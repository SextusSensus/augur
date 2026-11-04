#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.virtual_xarm_push_semantic_lineage import audit_virtual_xarm_push_semantic_lineage
def main()->int:
 p=argparse.ArgumentParser(description="Audit Round 664 virtual-xArm push semantic lineage");p.add_argument("--gate1",type=Path,default=ROOT/"data/round-664-virtual-xarm-push-source-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round664_gate2_virtual_xarm_push_semantic_lineage_policy.json");p.add_argument("--cache-root",type=Path,default=ROOT/"data/external-cache/lerobot-xarm-push-medium-50352b1");p.add_argument("--output",type=Path,default=ROOT/"data/round-664-virtual-xarm-push-semantic-lineage-certificate.json");a=p.parse_args();result=audit_virtual_xarm_push_semantic_lineage(a.gate1,a.policy,a.cache_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output.exists() and json.loads(a.output.read_text(encoding="utf-8"))!=result:raise ValueError("existing semantic-lineage certificate differs")
 a.output.write_text(payload,encoding="utf-8");print(payload,end="");return 0
if __name__=="__main__":raise SystemExit(main())
