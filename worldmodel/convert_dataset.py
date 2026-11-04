"""Convert a declaratively mapped external tabular dataset."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.converters import convert_tabular_dataset
def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("source",type=Path);parser.add_argument("output",type=Path);args=parser.parse_args();print(json.dumps(convert_tabular_dataset(args.source,args.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
