from __future__ import annotations
import argparse
from pathlib import Path
from src.external_aloha_episode_split import materialize_external_aloha_episode_split
from src.variable_scene_reasoning_contract import canonical
def main()->int:
    p=argparse.ArgumentParser(); p.add_argument("--gate2-evidence",type=Path,required=True); p.add_argument("--policy",type=Path,required=True); p.add_argument("--cache-root",type=Path,required=True); p.add_argument("--output",type=Path,required=True); a=p.parse_args()
    result=materialize_external_aloha_episode_split(a.gate2_evidence,a.policy,a.cache_root); a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_bytes(canonical(result)); print(result["episode_split_commitment_receipt_id"]); return 0
if __name__=="__main__": raise SystemExit(main())
