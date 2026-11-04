#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.pinned_panda_push_collection import collect_pinned_panda_push
def main()->int:
 p=argparse.ArgumentParser(description="Collect the Round 665 pinned nonvisual Panda push dataset");p.add_argument("--gate1",type=Path,default=ROOT/"data/round-665-pinned-panda-push-simulator-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round665_gate2_panda_push_collection_policy.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-665-panda-push-trajectories.npz");p.add_argument("--manifest",type=Path,default=ROOT/"data/round-665-panda-push-dataset-manifest.json");a=p.parse_args();result=collect_pinned_panda_push(a.gate1,a.policy,a.dataset,a.manifest);print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
