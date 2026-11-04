from __future__ import annotations
import argparse,json
from pathlib import Path
from src.hardware_telemetry_contract import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("input",type=Path);p.add_argument("--gate1",type=Path,default=ROOT/"data/round-670-hardware-shadow-readiness-audit-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round670_gate2_hardware_telemetry_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-canonical-hardware-shadow-input.json");a=p.parse_args();print(json.dumps(execute(a.gate1,a.policy,a.input,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
