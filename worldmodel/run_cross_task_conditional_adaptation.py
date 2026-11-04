from __future__ import annotations
import argparse
from pathlib import Path
from src.cross_task_conditional_adaptation import run_cross_task_conditional_adaptation
from src.variable_scene_reasoning_contract import canonical
def main()->int:
    p=argparse.ArgumentParser(description="Run the single preregistered adaptation and open the adapted test once.")
    for name in ("gate7-evidence","zero-shot-certificate","preregistration-certificate","tensorization-certificate","role-certificate","package-root","state-only-checkpoint","round659-objective","cache-root","bundle-root","output-checkpoint","output"): p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args(); result=run_cross_task_conditional_adaptation(a.gate7_evidence,a.zero_shot_certificate,a.preregistration_certificate,a.tensorization_certificate,a.role_certificate,a.package_root,a.state_only_checkpoint,a.round659_objective,a.cache_root,a.bundle_root,a.output_checkpoint); a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_bytes(canonical(result)); return 0
if __name__=="__main__": raise SystemExit(main())
