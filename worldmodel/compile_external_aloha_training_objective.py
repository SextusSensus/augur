from __future__ import annotations
import argparse
from pathlib import Path
from src.external_aloha_training_objective import compile_external_aloha_training_objective
from src.variable_scene_reasoning_contract import canonical
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--gate4-evidence",type=Path,required=True);p.add_argument("--tensor-certificate",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--bundle-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();result=compile_external_aloha_training_objective(a.gate4_evidence,a.tensor_certificate,a.policy,a.bundle_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical(result));print(result["training_objective_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
