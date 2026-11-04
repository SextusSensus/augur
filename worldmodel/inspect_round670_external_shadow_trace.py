from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_shadow_trace_intake import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("manifest",type=Path,nargs="?",default=ROOT/"examples/round670_hardware_shadow/external_submission/submission.json");p.add_argument("--gate6",type=Path,default=ROOT/"data/round-670-shadow-latency-evaluation-evidence.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round670_gate7_external_shadow_trace_intake_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-external-shadow-trace-intake.json");a=p.parse_args();print(json.dumps(execute(a.gate6,a.contract,a.manifest,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
