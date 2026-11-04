from __future__ import annotations
import json
from pathlib import Path
from experiments.round673_functional_equivalence_harness import audit
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main():
 r=audit(ROOT,ROOT/"specs/round673_gate3_functional_equivalence.json");(ROOT/"data/round-673-functional-equivalence.json").write_bytes(canonical(r));print(json.dumps({k:v for k,v in r.items() if k!='composer_cell_records'},indent=2));return 0 if r["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
