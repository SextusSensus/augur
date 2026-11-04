"""Create and inspect portable causal-trial provenance packages."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.trial_provenance import create_provenance,inspect_provenance
def main():
 p=argparse.ArgumentParser();c=p.add_subparsers(dest="command",required=True);create=c.add_parser("create");create.add_argument("--dataset-manifest",required=True,type=Path);create.add_argument("--test-artifact",required=True,type=Path);create.add_argument("--collection",required=True,type=Path);create.add_argument("--trials",required=True,type=Path);create.add_argument("--source-dir",required=True,type=Path);create.add_argument("--output",required=True,type=Path);inspect=c.add_parser("inspect");inspect.add_argument("--package",required=True,type=Path);a=p.parse_args()
 try:r=create_provenance(a.dataset_manifest,a.test_artifact,a.collection,a.trials,a.source_dir,a.output)if a.command=="create"else inspect_provenance(a.package)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":a.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
