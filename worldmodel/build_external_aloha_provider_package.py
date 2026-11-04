from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_aloha_learned_provider import build_external_aloha_provider_package
def main()->int:
 p=argparse.ArgumentParser(description="Build the content-addressed Round 659 learned ALOHA provider package.")
 p.add_argument("--gate8-evidence",type=Path,default=Path("data/round-659-external-aloha-blind-evaluation-evidence.json"));p.add_argument("--blind-certificate",type=Path,default=Path("data/round-659-external-aloha-blind-evaluation-certificate.json"));p.add_argument("--calibration-certificate",type=Path,default=Path("data/round-659-external-aloha-checkpoint-calibration-certificate.json"));p.add_argument("--policy",type=Path,default=Path("specs/round659_gate9_learned_provider_package_policy.json"));p.add_argument("--checkpoint",type=Path,default=Path("build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"));p.add_argument("--output-root",type=Path,default=Path("examples/round659_external_aloha_training/package"));a=p.parse_args();result=build_external_aloha_provider_package(a.gate8_evidence,a.blind_certificate,a.calibration_certificate,a.policy,a.checkpoint,a.output_root);print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
