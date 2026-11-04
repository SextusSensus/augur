#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
def main()->int:
    p=argparse.ArgumentParser(description="Run proposal-only typed multi-embodiment dynamics inference");p.add_argument("request",type=Path);p.add_argument("--package-root",type=Path,default=Path("build/round661-provider"));a=p.parse_args();sys.path.insert(0,str(a.package_root.resolve()));from provider import TypedMultiEmbodimentProvider;r=TypedMultiEmbodimentProvider(a.package_root).predict(json.loads(a.request.read_text(encoding="utf-8")));print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
