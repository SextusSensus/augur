#!/usr/bin/env python3
"""Package validated body-conditioned JSONL data without source edits."""
import argparse,json
from pathlib import Path
from src.body_conditioned_dataset_package import build_graph_dataset_package
parser=argparse.ArgumentParser();parser.add_argument("--records",type=Path,required=True);parser.add_argument("--mapping",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args();print(json.dumps(build_graph_dataset_package(args.records,args.mapping,args.output),indent=2,sort_keys=True))
