from __future__ import annotations
import argparse
from pathlib import Path
from src.dimension_dag_validator import compile_dimension_dag_validation
from src.variable_scene_reasoning_contract import canonical
def main()->int:
 p=argparse.ArgumentParser(description="Validate Round 657 SI dimensions and physical-law expression DAGs");p.add_argument("--gate1-evidence",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--laws",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_dimension_dag_validation(a.gate1_evidence,a.policy,a.laws);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical(r));print(r["dimension_dag_validation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
