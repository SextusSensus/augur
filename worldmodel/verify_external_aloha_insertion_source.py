from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_aloha_insertion_source import verify_external_aloha_insertion_source
from src.variable_scene_reasoning_contract import canonical
def main()->int:
 p=argparse.ArgumentParser(description="Verify the pinned Round 660 external ALOHA insertion source without visual data.");p.add_argument("--predecessor",type=Path,default=Path("data/round-659-packaging-regression-seal-evidence.json"));p.add_argument("--contract",type=Path,default=Path("specs/round660_gate1_external_insertion_source_contract.json"));p.add_argument("--cache-root",type=Path,default=Path("data/external-cache/lerobot-aloha-insertion-scripted-8ab660"));p.add_argument("--output",type=Path,default=Path("data/round-660-external-insertion-source-certificate.json"));a=p.parse_args();result=verify_external_aloha_insertion_source(a.predecessor,a.contract,a.cache_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
