"""Dry-run recursive dataset and embodiment onboarding without training."""
import argparse, json
from pathlib import Path
from src.recursive_onboarding import dry_run

if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--project",required=True,type=Path); args=parser.parse_args()
    print(json.dumps(dry_run(args.project),indent=2,sort_keys=True))
