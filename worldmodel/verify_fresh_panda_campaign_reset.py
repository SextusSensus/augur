#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_panda_campaign_reset import verify_fresh_panda_campaign_reset
def main()->int:
 p=argparse.ArgumentParser(description="Verify the Round 666 fresh Panda campaign reset");p.add_argument("--predecessor",type=Path,default=ROOT/"data/round-665-panda-push-training-protocol-failure-evidence.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round666_gate1_fresh_campaign_reset_contract.json");p.add_argument("--trainer",type=Path,default=ROOT/"src/panda_push_hybrid_training.py");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-665-panda-push-trajectories.npz");p.add_argument("--roles",type=Path,default=ROOT/"data/round-665-panda-push-episode-role-commitment.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-666-fresh-panda-campaign-reset-certificate.json");a=p.parse_args();result=verify_fresh_panda_campaign_reset(a.predecessor,a.contract,a.trainer,a.dataset,a.roles);payload=json.dumps(result,indent=2,sort_keys=True)+"\n";a.output.write_text(payload,encoding="utf-8");print(payload,end="");return 0
if __name__=="__main__":raise SystemExit(main())
