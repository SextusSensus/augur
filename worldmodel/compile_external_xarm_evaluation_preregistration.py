#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYTHON_ROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYTHON_ROOT))
from src.external_xarm_evaluation_preregistration import compile_external_xarm_evaluation_preregistration
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate4-evidence",type=Path,default=ROOT/"data/round-663-xarm-typed-transition-tensorization-evidence.json");p.add_argument("--tensor-certificate",type=Path,default=ROOT/"data/round-663-xarm-typed-transition-tensorization-certificate.json");p.add_argument("--source-evidence",type=Path,default=ROOT/"data/round-661-cross-embodiment-source-training-zero-shot-evidence.json");p.add_argument("--adaptation-evidence",type=Path,default=ROOT/"data/round-661-cross-embodiment-target-adaptation-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round663_gate5_xarm_cross_embodiment_evaluation_policy.json");p.add_argument("--architecture-source",type=Path,default=ROOT/"src/typed_token_dynamics.py");p.add_argument("--bundle-root",type=Path,default=ROOT/"build/round663-tensors");p.add_argument("--checkpoint-root",type=Path,default=ROOT/"build/round661-checkpoints");p.add_argument("--output",type=Path);a=p.parse_args();result=compile_external_xarm_evaluation_preregistration(a.gate4_evidence,a.tensor_certificate,a.source_evidence,a.adaptation_evidence,a.policy,a.architecture_source,a.bundle_root,a.checkpoint_root);payload=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output:a.output.write_text(payload,encoding="utf-8")
 else:print(payload,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
