from __future__ import annotations
import argparse,json
from pathlib import Path
from src.observation_receding_horizon_revalidation import compile_observation_receding_horizon_revalidation
def main()->int:
 p=argparse.ArgumentParser()
 for n in ("gate7","selection","gate6","objectives","constraints","gate7-policy","interventions","request","output"):p.add_argument("--"+n,type=Path,required=True)
 a=p.parse_args();r=compile_observation_receding_horizon_revalidation(a.gate7,a.selection,a.gate6,a.objectives,a.constraints,a.gate7_policy,a.interventions,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["observation_receding_horizon_revalidation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
