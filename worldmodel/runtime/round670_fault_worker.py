from __future__ import annotations
import argparse,sys,time
from pathlib import Path
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("mode",choices=("hang","crash","malformed"));p.add_argument("--output",type=Path);a=p.parse_args()
 if a.mode=="hang":time.sleep(5.0);return 0
 if a.mode=="crash":return 23
 if a.output is None:return 24
 a.output.write_text("{malformed",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
