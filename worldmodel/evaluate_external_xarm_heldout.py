#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYTHON_ROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYTHON_ROOT))
from src.external_xarm_heldout_evaluation import evaluate_external_xarm_heldout
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate7-certificate",type=Path,default=ROOT/"data/round-663-xarm-target-adaptation-certificate.json");p.add_argument("--gate7-evidence",type=Path,default=ROOT/"data/round-663-xarm-target-adaptation-evidence.json");p.add_argument("--gate6-certificate",type=Path,default=ROOT/"data/round-663-xarm-zero-shot-calibration-certificate.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round663_gate5_xarm_cross_embodiment_evaluation_policy.json");p.add_argument("--roles",type=Path,default=ROOT/"data/round-663-xarm-episode-role-commitment.json");p.add_argument("--bundle-root",type=Path,default=ROOT/"build/round663-tensors");p.add_argument("--cache-root",type=Path,default=ROOT/"data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23");p.add_argument("--checkpoint-root",type=Path,default=ROOT/"build/round663-checkpoints");p.add_argument("--source-checkpoint-root",type=Path,default=ROOT/"build/round661-checkpoints");p.add_argument("--output",type=Path);a=p.parse_args();result=evaluate_external_xarm_heldout(a.gate7_certificate,a.gate7_evidence,a.gate6_certificate,a.policy,a.roles,a.bundle_root,a.cache_root,a.checkpoint_root,a.source_checkpoint_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output:a.output.write_text(payload,encoding="utf-8")
 else:print(payload,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
