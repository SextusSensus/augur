from __future__ import annotations
import argparse,json
from pathlib import Path
from src.shadow_latency_evaluation import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--authorization",type=Path,default=ROOT/"data/round-670-shadow-latency-evaluation-authorization-evidence.json");p.add_argument("--preregistration",type=Path,default=ROOT/"specs/round670_gate6_shadow_latency_preregistration.json");p.add_argument("--fixture",type=Path,default=ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-shadow-latency-evaluation.json");a=p.parse_args();result=execute(ROOT,a.authorization,a.preregistration,a.fixture,a.output);print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
