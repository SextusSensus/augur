from __future__ import annotations
import argparse
from pathlib import Path
from src.external_aloha_tensorization import tensorize_external_aloha_transitions
from src.variable_scene_reasoning_contract import canonical
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--gate3-evidence",type=Path,required=True);p.add_argument("--split-certificate",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--cache-root",type=Path,required=True);p.add_argument("--bundle-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();result=tensorize_external_aloha_transitions(a.gate3_evidence,a.split_certificate,a.policy,a.cache_root,a.bundle_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical(result));print(result["causal_tensorization_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
