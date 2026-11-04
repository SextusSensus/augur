from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from src.variable_scene_reasoning_contract import canonical
from src.xarm_proposal_provider_package import package_xarm_proposal_provider

def main()->int:
    p=argparse.ArgumentParser(description="Package the Round 663 heldout-rejected proposal-only xArm provider")
    p.add_argument("--gate8-certificate",type=Path,default=Path("data/round-663-xarm-heldout-evaluation-certificate.json"));p.add_argument("--gate8-evidence",type=Path,default=Path("data/round-663-xarm-heldout-evaluation-evidence.json"));p.add_argument("--tensor-certificate",type=Path,default=Path("data/round-663-xarm-typed-transition-tensorization-certificate.json"));p.add_argument("--checkpoint",type=Path,default=Path("build/round663-checkpoints/round663-adapted-shared.safetensors"));p.add_argument("--descriptor",type=Path,default=Path("build/round663-tensors/xarm-input-descriptor.npy"));p.add_argument("--runtime-source",type=Path,default=Path("src/xarm_proposal_provider.py"));p.add_argument("--architecture-source",type=Path,default=Path("src/typed_token_dynamics.py"));p.add_argument("--output-root",type=Path,default=Path("build/round663-provider"));p.add_argument("--certificate",type=Path,default=Path("data/round-663-xarm-proposal-provider-package-certificate.json"));a=p.parse_args();r=package_xarm_proposal_provider(a.gate8_certificate,a.gate8_evidence,a.tensor_certificate,a.checkpoint,a.descriptor,a.runtime_source,a.architecture_source,a.output_root);r["provider_package_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();content=canonical(r)
    if a.certificate.exists() and a.certificate.read_bytes()!=content: raise ValueError("existing package certificate differs")
    a.certificate.write_bytes(content);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
