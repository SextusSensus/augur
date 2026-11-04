#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path
from src.typed_multiembodiment_provider_package import package_typed_multiembodiment_provider
from src.variable_scene_reasoning_contract import canonical

def main() -> int:
    p=argparse.ArgumentParser(description="Package the Round 661 proposal-only typed multi-embodiment provider")
    p.add_argument("--gate8-certificate",type=Path,default=Path("data/round-661-cross-embodiment-heldout-evaluation-certificate.json"));p.add_argument("--gate8-evidence",type=Path,default=Path("data/round-661-cross-embodiment-heldout-evaluation-evidence.json"));p.add_argument("--gate6-certificate",type=Path,default=Path("data/round-661-cross-embodiment-source-training-zero-shot-certificate.json"));p.add_argument("--gate7-certificate",type=Path,default=Path("data/round-661-cross-embodiment-target-adaptation-certificate.json"));p.add_argument("--bundle-root",type=Path,default=Path("data/round-661-shared-typed-transition-tensors"));p.add_argument("--checkpoint-root",type=Path,default=Path("build/round661-checkpoints"));p.add_argument("--runtime-source",type=Path,default=Path("src/typed_multiembodiment_provider.py"));p.add_argument("--architecture-source",type=Path,default=Path("src/typed_token_dynamics.py"));p.add_argument("--output-root",type=Path,default=Path("build/round661-provider"));p.add_argument("--certificate",type=Path,default=Path("data/round-661-typed-multiembodiment-provider-package-certificate.json"));a=p.parse_args();r=package_typed_multiembodiment_provider(a.gate8_certificate,a.gate8_evidence,a.gate6_certificate,a.gate7_certificate,a.bundle_root,a.checkpoint_root,a.runtime_source,a.architecture_source,a.output_root);r["provider_package_receipt_id"]=__import__("hashlib").sha256(canonical(r)).hexdigest();a.certificate.write_bytes(canonical(r));print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
