from __future__ import annotations
import argparse,json
from pathlib import Path
from src.adapted_aloha_insertion_provider import build_adapted_aloha_insertion_package
def main()->int:
 p=argparse.ArgumentParser();
 for name in ("gate8-evidence","adaptation-certificate","calibration-certificate","zero-shot-certificate","policy","checkpoint","round659-package","output-root"):p.add_argument("--"+name,type=Path,required=True)
 a=p.parse_args();result=build_adapted_aloha_insertion_package(a.gate8_evidence,a.adaptation_certificate,a.calibration_certificate,a.zero_shot_certificate,a.policy,a.checkpoint,a.round659_package,a.output_root);print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
