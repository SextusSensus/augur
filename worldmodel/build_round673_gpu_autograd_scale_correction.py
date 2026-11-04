from __future__ import annotations
import json
from pathlib import Path
from experiments.round673_gpu_autograd_scale_correction_harness import audit
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main():
 r=audit(ROOT,ROOT/"specs/round673_gate1_gpu_autograd_and_scale_correction.json");(ROOT/"data/round-673-gpu-autograd-scale-correction.json").write_bytes(canonical(r));print(json.dumps(r,indent=2));return 0 if r["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
