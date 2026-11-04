from __future__ import annotations
import argparse,json
from pathlib import Path
from src.shadow_process_fault_matrix import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate4",type=Path,default=ROOT/"data/round-670-independent-shadow-supervisor-evidence.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-shadow-process-fault-matrix.json");a=p.parse_args();result=execute(ROOT,a.gate4,a.output);print(json.dumps(result,indent=2));return 0 if result["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
