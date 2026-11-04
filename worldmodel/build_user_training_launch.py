#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.user_training_launch import build_user_training_launch,preflight_user_training_launch
def main()->int:
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("build");
 for name in ("job","fit-envelope","trainer-spec","pytorch-binding","output"):a.add_argument(f"--{name}",dest=name.replace("-","_"),type=Path,required=True)
 b=sub.add_parser("preflight");b.add_argument("--launch",type=Path,required=True);x=p.parse_args();result=preflight_user_training_launch(x.launch) if x.command=="preflight" else build_user_training_launch(x.job,x.fit_envelope,x.trainer_spec,x.pytorch_binding,x.output);print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
